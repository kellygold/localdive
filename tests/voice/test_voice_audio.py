import subprocess
import sys
import threading
import time

import numpy as np
import pytest

from localdive.voice import audio
from localdive.voice.audio import AudioError, AudioPlayer, Microphone, list_devices


class CallbackStop(Exception):
    pass


class FakeStream:
    """A PortAudio stream. The test plays the audio thread and calls the callback itself."""

    latency = 0.0

    def __init__(self, **kwargs: object) -> None:
        self.kwargs = kwargs
        self.active = False
        self.closed = False

    def start(self) -> None:
        self.active = True

    def stop(self) -> None:
        self.active = False

    def close(self) -> None:
        self.active = False
        self.closed = True

    def hear(self, block: np.ndarray) -> None:
        self.kwargs["callback"](block, len(block), None, None)

    def play(self, frames: int) -> np.ndarray:
        out = np.full((frames, 1), 9.0, dtype=np.float32)
        try:
            self.kwargs["callback"](out, frames, None, None)
        except CallbackStop:
            self.active = False
        return out[:, 0]


class FakePortAudio:
    """Stands in for the sounddevice module."""

    CallbackStop = CallbackStop

    def __init__(self) -> None:
        self.inputs: list[FakeStream] = []
        self.outputs: list[FakeStream] = []
        self.error: Exception | None = None
        self.restarts = 0
        self.devices = [
            {
                "name": "Mic",
                "hostapi": 0,
                "max_input_channels": 2,
                "max_output_channels": 0,
                "default_samplerate": 48_000.0,
            },
            {
                "name": "Speakers",
                "hostapi": 0,
                "max_input_channels": 0,
                "max_output_channels": 2,
                "default_samplerate": 44_100.0,
            },
        ]
        self.default = type("Default", (), {"device": (0, 1)})()

    def _stream(self, streams: list[FakeStream], kwargs: dict[str, object]) -> FakeStream:
        if self.error is not None:
            raise self.error
        streams.append(FakeStream(**kwargs))
        return streams[-1]

    def InputStream(self, **kwargs: object) -> FakeStream:
        return self._stream(self.inputs, kwargs)

    def OutputStream(self, **kwargs: object) -> FakeStream:
        return self._stream(self.outputs, kwargs)

    def query_devices(self) -> list[dict]:
        return self.devices

    def query_hostapis(self) -> list[dict]:
        return [{"name": "Fake API"}]

    def _terminate(self) -> None:
        assert not any(stream.active for stream in self.outputs), "this would cut a reply"
        self.restarts += 1

    def _initialize(self) -> None:
        pass


def test_voice_modules_import_without_an_audio_server() -> None:
    script = """
import builtins

class PortAudioError(Exception):
    pass

original_import = builtins.__import__

def blocked_import(name, *args, **kwargs):
    if name == "sounddevice":
        raise PortAudioError("Error initializing PortAudio: PulseAudio_Initialize failed")
    return original_import(name, *args, **kwargs)

builtins.__import__ = blocked_import
import localdive.voice.audio
import localdive.voice.tts
"""
    result = subprocess.run(
        [sys.executable, "-c", script],
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, result.stderr


@pytest.fixture
def pa(monkeypatch: pytest.MonkeyPatch) -> FakePortAudio:
    fake = FakePortAudio()
    monkeypatch.setattr(audio, "_portaudio", lambda: fake)
    monkeypatch.setattr(audio, "_outputs", set())
    return fake


def test_list_devices(pa: FakePortAudio) -> None:
    devices = list_devices()

    assert [d.name for d in devices] == ["Mic", "Speakers"]
    assert (devices[0].index, devices[0].inputs, devices[0].outputs, devices[0].sample_rate) == (
        0,
        2,
        0,
        48_000.0,
    )
    assert devices[0].host_api == "Fake API"
    assert devices[0].default_input is True


def test_missing_sounddevice_module_is_reported_plainly(monkeypatch: pytest.MonkeyPatch) -> None:
    import builtins

    real_import = builtins.__import__

    def blocked(name: str, *args: object, **kwargs: object) -> object:
        if name == "sounddevice":
            raise ImportError("No module named 'sounddevice'")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", blocked)

    with pytest.raises(AudioError) as info:
        list_devices()
    assert "localdive[voice] from source" in str(info.value)
    assert "https://github.com/EschatiaLabs/localdive#install" in str(info.value)
    assert "\n" not in str(info.value)


def test_portaudio_initialization_failure_is_an_audio_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import builtins

    real_import = builtins.__import__

    def blocked(name: str, *args: object, **kwargs: object) -> object:
        if name == "sounddevice":
            raise RuntimeError(
                "Error initializing PortAudio: PulseAudio_Initialize: Can't connect to server"
            )
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", blocked)

    with pytest.raises(AudioError, match="PulseAudio_Initialize") as info:
        list_devices()

    assert "Can't connect to server" in str(info.value)


def test_microphone_hands_out_mono_16khz_blocks_until_it_is_closed(pa: FakePortAudio) -> None:
    blocks: list[np.ndarray] = []
    microphone = Microphone(blocks.append, device=3)

    microphone.open()
    microphone.open()

    assert len(pa.inputs) == 1
    stream = pa.inputs[0]
    assert stream.kwargs["samplerate"] == 16_000
    assert stream.kwargs["channels"] == 1
    assert stream.kwargs["dtype"] == "float32"
    assert stream.kwargs["device"] == 3
    memory = np.full((512, 1), 0.5, dtype=np.float32)
    stream.hear(memory)
    memory.fill(0)  # PortAudio reuses its buffer
    assert blocks[0].shape == (512,)
    assert blocks[0].min() == 0.5

    microphone.close()
    assert stream.closed
    microphone.open()
    assert len(pa.inputs) == 2


def test_microphone_that_does_not_open_says_why_and_can_be_tried_again(pa: FakePortAudio) -> None:
    microphone = Microphone(lambda block: None)
    pa.error = ValueError("No input device matching 'x'")
    with pytest.raises(AudioError, match="No input device"):
        microphone.open()

    pa.error = None
    microphone.open()
    assert pa.inputs[0].active


def test_player_plays_chunks_without_gaps_and_returns_at_the_end(pa: FakePortAudio) -> None:
    played: list[tuple[np.ndarray, int]] = []
    player = AudioPlayer(device=1, on_play=lambda block, rate: played.append((block, rate)))
    player.begin()
    player.enqueue(np.full(300, 0.5, dtype=np.float32), 24_000)
    player.enqueue(np.full(300, 0.25, dtype=np.float32), 24_000)
    player.end()

    assert len(pa.outputs) == 1
    stream = pa.outputs[0]
    assert (stream.kwargs["samplerate"], stream.kwargs["device"]) == (24_000, 1)
    heard = stream.play(512)
    assert heard[:300].tolist() == [0.5] * 300
    assert heard[300:].tolist() == [0.25] * 212
    assert played[0][0].tolist() == heard.tolist()
    assert played[0][1] == 24_000

    done = threading.Thread(target=player.drain)
    done.start()
    done.join(0.05)
    assert done.is_alive()
    last = stream.play(512)
    assert last[:88].tolist() == [0.25] * 88
    assert last[88:].tolist() == [0.0] * 424
    done.join(1)
    assert not done.is_alive()


def test_player_is_silent_one_block_after_stop(pa: FakePortAudio) -> None:
    player = AudioPlayer()
    player.begin()
    player.enqueue(np.ones(48_000, dtype=np.float32), 24_000)
    pa.outputs[0].play(512)
    done = threading.Thread(target=player.drain)
    done.start()

    started = time.monotonic()
    player.stop()
    done.join(1)
    assert time.monotonic() - started < 0.1
    player.enqueue(np.ones(100, dtype=np.float32), 24_000)  # the model is still working
    assert pa.outputs[0].play(512).max() == 0

    player.begin()
    player.enqueue(np.ones(100, dtype=np.float32), 24_000)
    assert pa.outputs[0].play(512)[:100].min() == 1


def test_player_closes_the_device_when_nothing_is_said(pa: FakePortAudio) -> None:
    player = AudioPlayer()
    player.begin()
    player.enqueue(np.ones(100, dtype=np.float32), 8_000)
    player.end()
    for _ in range(40):
        pa.outputs[0].play(512)
    assert pa.outputs[0].active is True  # the echo filter needs the same stream for the next reply
    for _ in range(600):
        pa.outputs[0].play(512)
    assert pa.outputs[0].active is False

    player.begin()
    player.enqueue(np.ones(100, dtype=np.float32), 8_000)
    assert len(pa.outputs) == 2
    assert pa.outputs[0].closed


def test_player_without_a_device_reports_it(pa: FakePortAudio) -> None:
    pa.error = ValueError("Error querying device -1")
    player = AudioPlayer()
    player.begin()
    with pytest.raises(AudioError, match="querying device"):
        player.enqueue(np.ones(100, dtype=np.float32), 24_000)
    player.drain()


def test_a_dead_speaker_does_not_hang_the_session(
    pa: FakePortAudio, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(audio, "_DEAD_SECONDS", 0.05)
    monkeypatch.setattr(audio, "_POLL", 0.02)
    player = AudioPlayer()
    player.begin()
    player.enqueue(np.ones(100, dtype=np.float32), 24_000)
    with pytest.raises(AudioError, match="does not take any sound"):
        player.drain()


def test_new_devices_are_found_unless_a_reply_plays(pa: FakePortAudio) -> None:
    player = AudioPlayer()
    player.begin()
    player.enqueue(np.ones(100, dtype=np.float32), 24_000)
    pa.outputs[0].play(50)
    audio.refresh_devices()
    assert pa.restarts == 0

    pa.outputs[0].play(512)
    pa.outputs[0].play(512)  # only silence follows
    audio.refresh_devices()
    assert pa.restarts == 1
    assert pa.outputs[0].closed


def test_resolve_device_prefers_wasapi_when_same_name_repeats_across_host_apis(
    pa: FakePortAudio,
) -> None:
    pa.devices = [
        {
            "name": "Headset Hands-Free AG Audio",
            "hostapi": 0,
            "max_input_channels": 1,
            "max_output_channels": 0,
            "default_samplerate": 44_100.0,
        },
        {
            "name": "Headset Hands-Free AG Audio",
            "hostapi": 1,
            "max_input_channels": 1,
            "max_output_channels": 0,
            "default_samplerate": 16_000.0,
        },
        {
            "name": "Headset Hands-Free AG Audio",
            "hostapi": 2,
            "max_input_channels": 1,
            "max_output_channels": 0,
            "default_samplerate": 16_000.0,
        },
        {
            "name": "Headset Stereo",
            "hostapi": 0,
            "max_input_channels": 0,
            "max_output_channels": 2,
            "default_samplerate": 44_100.0,
        },
        {
            "name": "Headset Stereo",
            "hostapi": 1,
            "max_input_channels": 0,
            "max_output_channels": 2,
            "default_samplerate": 44_100.0,
        },
    ]
    pa.query_hostapis = lambda: [  # type: ignore[method-assign]
        {"name": "Windows DirectSound"},
        {"name": "Windows WASAPI"},
        {"name": "Windows WDM-KS"},
    ]

    assert audio.resolve_device("Headset Hands-Free AG Audio", kind="input") == 1
    assert (
        audio.resolve_device("Headset Hands-Free AG Audio, Windows DirectSound", kind="input") == 0
    )
    assert audio.resolve_device("Headset Stereo", kind="output") == 4

    mic = Microphone(lambda block: None, device="Headset Hands-Free AG Audio")
    mic.open()
    assert pa.inputs[0].kwargs["device"] == 1
    mic.close()

    player = AudioPlayer(device="Headset Stereo")
    player.begin()
    player.enqueue(np.ones(64, dtype=np.float32), 24_000)
    assert pa.outputs[0].kwargs["device"] == 4
    player.close()


def test_resolve_device_does_not_guess_between_different_devices(pa: FakePortAudio) -> None:
    pa.devices = [
        {
            "name": "USB Desk Mic",
            "hostapi": 0,
            "max_input_channels": 1,
            "max_output_channels": 0,
            "default_samplerate": 48_000.0,
        },
        {
            "name": "USB Headset Mic",
            "hostapi": 0,
            "max_input_channels": 1,
            "max_output_channels": 0,
            "default_samplerate": 16_000.0,
        },
    ]
    pa.query_hostapis = lambda: [{"name": "Windows WASAPI"}]  # type: ignore[method-assign]

    assert audio.resolve_device("USB", kind="input") == "USB"
    assert audio.resolve_device(7, kind="input") == 7
    assert audio.resolve_device(None, kind="input") is None
    assert audio.resolve_device("   ", kind="input") is None


@pytest.mark.parametrize(("platform", "blocksize"), [("darwin", 480), ("win32", 0), ("linux", 0)])
def test_only_macos_gets_a_fixed_output_block(
    pa: FakePortAudio, monkeypatch: pytest.MonkeyPatch, platform: str, blocksize: int
) -> None:
    monkeypatch.setattr(audio.sys, "platform", platform)
    player = AudioPlayer()
    player.begin()
    player.enqueue(np.ones(10, dtype=np.float32), 24_000)
    assert pa.outputs[0].kwargs["blocksize"] == blocksize
    player.close()
