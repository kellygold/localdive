"""Microphone and speaker through sounddevice (PortAudio).

sounddevice opens PortAudio when it is imported, which fails without an audio server (headless
machines, CI, SSH). It is imported when audio is needed, so importing localdive never touches
the audio hardware. Every failure is an AudioError that says what went wrong.
"""

from __future__ import annotations

import sys
import threading
import time
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass
from types import ModuleType
from typing import Literal

import numpy as np

SAMPLE_RATE = 16_000
BLOCK = 512
_IDLE_SECONDS = 30.0
"""The output stays open for the next reply, because the echo filter learns its delay. An output
that never closes would keep laptops awake and headsets busy."""
_MAC_BLOCK_SECONDS = 0.02
"""Core Audio can ask for less than a millisecond at a time, and then the reply crackles as soon as
another thread is busy. Other systems choose the length of a block themselves."""
_DEAD_SECONDS = 3.0
_POLL = 0.2

_devices = threading.RLock()
"""Held while a device opens or the list of devices is read again."""
_outputs: set[AudioPlayer] = set()
"""Players with an open output stream."""


class AudioError(RuntimeError):
    """Audio I/O is unavailable on this machine."""


class SilentMicrophone(AudioError):
    """A microphone capture contains only zero samples."""


def _portaudio() -> ModuleType:
    try:
        import sounddevice
    except ImportError as exc:
        raise AudioError(
            "audio is unavailable: sounddevice is not installed. "
            "Install localdive[voice] from source: "
            "https://github.com/EschatiaLabs/localdive#install"
        ) from exc
    except Exception as exc:  # no PortAudio library or no audio server
        raise AudioError(f"audio is unavailable: {exc}") from exc
    return sounddevice


@dataclass(frozen=True)
class Device:
    index: int
    name: str
    inputs: int
    outputs: int
    sample_rate: float
    host_api: str = "unknown"
    default_input: bool = False


def refresh_devices() -> None:
    """See devices that were plugged in since the start. PortAudio lists them only once.

    Nothing happens while a reply plays, because this would cut it off.
    """
    with _devices:
        if any(player._stream.active and not player._idle for player in _outputs):
            return
        for player in list(_outputs):
            player._close_stream()
        pa = _portaudio()
        pa._terminate()
        pa._initialize()


def list_devices() -> list[Device]:
    """Every input and output PortAudio can see."""
    pa = _portaudio()
    try:
        devices = pa.query_devices()
        host_apis = pa.query_hostapis()
        default_input = pa.default.device[0]
    except Exception as exc:
        raise AudioError(f"audio is unavailable: {exc}") from exc
    return [
        Device(
            index=index,
            name=str(info["name"]),
            inputs=int(info["max_input_channels"]),
            outputs=int(info["max_output_channels"]),
            sample_rate=float(info["default_samplerate"]),
            host_api=str(host_apis[info["hostapi"]]["name"]),
            default_input=index == default_input,
        )
        for index, info in enumerate(devices)
    ]


_HOST_API_PRIORITY: tuple[str, ...] = (
    "windows wasapi",
    "core audio",
    "pipewire",
    "pulseaudio",
    "alsa",
    "windows directsound",
    "mme",
)


def _host_api_rank(host_api: str) -> int:
    name = host_api.strip().lower()
    try:
        return _HOST_API_PRIORITY.index(name)
    except ValueError:
        return len(_HOST_API_PRIORITY)


def resolve_device(
    device: int | str | None, *, kind: Literal["input", "output"]
) -> int | str | None:
    """Resolve a configured device name across host APIs without guessing between different devices.

    On Windows, PortAudio often exposes the same physical microphone or speaker under multiple host
    APIs (MME, DirectSound, WASAPI), causing ``sounddevice`` to raise ``Multiple ... devices found``
    for an unambiguous name. When all matching endpoints share the same device name, prefer the
    highest-priority host API (e.g. WASAPI). Explicit ``"Name, Host API"`` strings always win.
    """
    if device is None or isinstance(device, int):
        return device
    needle = device.strip().lower()
    if not needle:
        return None
    try:
        candidates = [
            item
            for item in list_devices()
            if (item.inputs > 0 if kind == "input" else item.outputs > 0)
        ]
    except AudioError:
        return device
    if not candidates:
        return device

    def pick(matches: list[Device]) -> int:
        best = min(
            matches,
            key=lambda item: (
                _host_api_rank(item.host_api),
                not (kind == "input" and item.default_input),
                item.index,
            ),
        )
        return best.index

    explicit = [item for item in candidates if f"{item.name}, {item.host_api}".lower() == needle]
    if len(explicit) == 1:
        return explicit[0].index

    exact = [item for item in candidates if item.name.lower() == needle]
    if exact:
        return pick(exact)

    partial = [
        item
        for item in candidates
        if needle in item.name.lower() or needle in f"{item.name}, {item.host_api}".lower()
    ]
    if partial and len({item.name.lower() for item in partial}) == 1:
        return pick(partial)

    return device


def measure_latency(device: int | str | None = None) -> float:
    """Round-trip milliseconds of a short capture, for ``localdive doctor --voice``."""
    pa = _portaudio()
    resolved = resolve_device(device, kind="input")
    started = time.monotonic()
    try:
        samples = pa.rec(800, samplerate=SAMPLE_RATE, channels=1, dtype="float32", device=resolved)
        pa.wait()
    except Exception as exc:
        raise AudioError(f"audio is unavailable: {exc}") from exc
    if not np.any(samples):
        raise SilentMicrophone("The microphone recorded only silence.")
    return (time.monotonic() - started) * 1000.0


class Microphone:
    """Hands mono float32 blocks at 16 kHz to ``on_block`` while it is open.

    ``on_block`` runs on the audio thread and must return at once.
    """

    def __init__(
        self, on_block: Callable[[np.ndarray], None], device: int | str | None = None
    ) -> None:
        self.on_block = on_block
        self.device = device
        self._stream: object | None = None

    def open(self) -> None:
        with _devices:
            if self._stream is not None:
                return
            try:
                resolved = resolve_device(self.device, kind="input")
                self._stream = _portaudio().InputStream(
                    samplerate=SAMPLE_RATE,
                    channels=1,
                    dtype="float32",
                    blocksize=BLOCK,
                    device=resolved,
                    callback=self._on_data,
                )
                self._stream.start()
            except Exception as exc:
                self.close()
                raise AudioError(str(exc)) from exc

    def close(self) -> None:
        with _devices:
            stream, self._stream = self._stream, None
            if stream is not None:
                stream.close()

    def _on_data(self, indata: np.ndarray, frames: int, time_info: object, status: object) -> None:
        self.on_block(np.array(indata[:, 0], dtype=np.float32))


class AudioPlayer:
    """Plays chunks in order and without gaps on an output device.

    ``stop()`` is heard within one audio block. ``on_play`` gets every block that the device
    takes and its sample rate, also the silent ones. It runs on the audio thread.
    """

    def __init__(
        self,
        device: int | str | None = None,
        on_play: Callable[[np.ndarray, int], None] = lambda block, rate: None,
    ) -> None:
        self.device = device
        self._on_play = on_play
        self._chunks: deque[np.ndarray] = deque()
        self._lock = threading.Lock()
        self._ended = False
        self._played = threading.Event()
        self._stopped = threading.Event()
        self._stream: object | None = None
        self._rate = 0
        self._idle = 0
        self._beat = 0.0

    def begin(self) -> None:
        """Prepare a new utterance."""
        with self._lock:
            self._chunks.clear()
            self._ended = False
        self._played.clear()
        self._stopped.clear()

    def enqueue(self, samples: np.ndarray, sample_rate: int) -> None:
        if self._stopped.is_set():
            return
        with self._lock:
            self._chunks.append(np.asarray(samples, dtype=np.float32).reshape(-1))
        self._open(int(sample_rate))

    def end(self) -> None:
        """No more chunks follow, so drain() returns once everything has played."""
        with self._lock:
            self._ended = True
            if not self._chunks:
                self._played.set()

    def stop(self) -> None:
        """Interrupt playback. Safe from any thread."""
        self._stopped.set()
        with self._lock:
            self._chunks.clear()
        self._played.set()

    def drain(self) -> None:
        """Block until the user has heard everything or stop() was called."""
        while not self._played.wait(_POLL):
            if self._chunks and time.monotonic() - self._beat > _DEAD_SECONDS:
                self.close()
                raise AudioError("the speaker does not take any sound")
        # The device still holds what was handed over last.
        self._stopped.wait(getattr(self._stream, "latency", 0.0))

    def close(self) -> None:
        self.stop()
        self._close_stream()

    def _close_stream(self) -> None:
        with _devices:
            stream, self._stream = self._stream, None
            if stream is not None:
                _outputs.discard(self)
                stream.close()

    def _open(self, sample_rate: int) -> None:
        with _devices:
            if self._stream is not None and self._stream.active and sample_rate == self._rate:
                return
            self._close_stream()
            self._rate, self._idle, self._beat = sample_rate, 0, time.monotonic()
            try:
                resolved = resolve_device(self.device, kind="output")
                mac = sys.platform == "darwin"
                blocksize = round(sample_rate * _MAC_BLOCK_SECONDS) if mac else 0
                self._stream = _portaudio().OutputStream(
                    samplerate=sample_rate,
                    channels=1,
                    dtype="float32",
                    blocksize=blocksize,
                    device=resolved,
                    callback=self._fill,
                )
                _outputs.add(self)
                self._stream.start()
            except Exception as exc:
                self.close()
                raise AudioError(str(exc)) from exc

    def _fill(self, outdata: np.ndarray, frames: int, time_info: object, status: object) -> None:
        self._beat = time.monotonic()
        outdata.fill(0)
        filled = 0
        with self._lock:
            while filled < frames and self._chunks:
                chunk = self._chunks[0]
                part = chunk[: frames - filled]
                outdata[filled : filled + part.size, 0] = part
                filled += part.size
                if part.size == chunk.size:
                    self._chunks.popleft()
                else:
                    self._chunks[0] = chunk[part.size :]
            if self._ended and not self._chunks:
                self._played.set()
        self._on_play(outdata[:, 0].copy(), self._rate)
        self._idle = 0 if filled else self._idle + frames
        if self._idle > _IDLE_SECONDS * self._rate:
            raise _portaudio().CallbackStop
