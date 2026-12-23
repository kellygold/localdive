import base64
import ctypes
import math
import os
import subprocess
import sys
from collections.abc import Callable, Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from functools import cache
from io import BytesIO
from typing import Any

import mss
from PIL import Image

from localdive.interfaces import Screen, Shot
from localdive.perception.windows import Window, make_windows

_STANDARD_DPI = 96.0
_MONITOR_DEFAULTTONEAREST = 2
_MDT_EFFECTIVE_DPI = 0
_REAL_WINDLL = getattr(ctypes, "WinDLL", None)


class _WinRect(ctypes.Structure):
    _fields_ = [
        ("left", ctypes.c_int32),
        ("top", ctypes.c_int32),
        ("right", ctypes.c_int32),
        ("bottom", ctypes.c_int32),
    ]


@dataclass(frozen=True)
class WindowInfo:
    title: str = ""
    app: str = ""


def enable_dpi_awareness() -> None:
    if sys.platform != "win32":
        return
    with suppress(AttributeError, OSError):
        ctypes.windll.shcore.SetProcessDpiAwareness(2)


def _load_win32_dpi_functions(windll_cls: Any) -> tuple[Any, Any] | None:
    if windll_cls is None:
        return None
    try:
        user32 = windll_cls("user32")
        shcore = windll_cls("shcore")
        monitor_from_rect = user32.MonitorFromRect
        get_dpi_for_monitor = shcore.GetDpiForMonitor
    except (AttributeError, OSError):
        return None
    with suppress(AttributeError, TypeError):
        monitor_from_rect.argtypes = [ctypes.POINTER(_WinRect), ctypes.c_uint32]
        monitor_from_rect.restype = ctypes.c_void_p
        get_dpi_for_monitor.argtypes = [
            ctypes.c_void_p,
            ctypes.c_int32,
            ctypes.POINTER(ctypes.c_uint32),
            ctypes.POINTER(ctypes.c_uint32),
        ]
        get_dpi_for_monitor.restype = ctypes.c_int32
    return monitor_from_rect, get_dpi_for_monitor


@cache
def _cached_win32_dpi_functions() -> tuple[Any, Any] | None:
    return _load_win32_dpi_functions(_REAL_WINDLL)


def _windows_display_scale(area: dict[str, int]) -> float:
    windll_cls = getattr(ctypes, "WinDLL", None)
    if windll_cls is None:
        return 1.0
    funcs = (
        _cached_win32_dpi_functions()
        if windll_cls is _REAL_WINDLL and _REAL_WINDLL is not None
        else _load_win32_dpi_functions(windll_cls)
    )
    if funcs is None:
        return 1.0
    monitor_from_rect, get_dpi_for_monitor = funcs
    left = int(area["left"])
    top = int(area["top"])
    rect = _WinRect(left, top, left + max(1, int(area["width"])), top + max(1, int(area["height"])))
    try:
        monitor = monitor_from_rect(ctypes.byref(rect), _MONITOR_DEFAULTTONEAREST)
        if not monitor:
            return 1.0
        dpi_x = ctypes.c_uint32()
        dpi_y = ctypes.c_uint32()
        status = get_dpi_for_monitor(
            monitor,
            _MDT_EFFECTIVE_DPI,
            ctypes.byref(dpi_x),
            ctypes.byref(dpi_y),
        )
    except (AttributeError, OSError, TypeError, ctypes.ArgumentError):
        return 1.0
    if status != 0 or dpi_x.value == 0:
        return 1.0
    scale = dpi_x.value / _STANDARD_DPI
    return scale if math.isfinite(scale) and scale >= 1.0 else 1.0


def _read_x11_resources() -> str | None:
    if not os.environ.get("DISPLAY"):
        return None
    try:
        from Xlib import Xatom, display  # type: ignore[import-untyped]

        conn = display.Display()
        try:
            prop = conn.screen().root.get_full_property(Xatom.RESOURCE_MANAGER, Xatom.STRING)
        finally:
            conn.close()
        if prop is None or not prop.value:
            return ""
        raw = prop.value
        return raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else str(raw)
    except Exception:
        pass
    try:
        result = subprocess.run(
            ["xrdb", "-query"],
            capture_output=True,
            text=True,
            timeout=1.0,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout if result.returncode == 0 else None


def _parse_xft_dpi(resources: str) -> float | None:
    dpi: float | None = None
    for line in resources.splitlines():
        stripped = line.strip()
        if not stripped or stripped.startswith("!"):
            continue
        key, sep, value = stripped.partition(":")
        if not sep:
            continue
        if key.strip() in {"Xft.dpi", "*Xft.dpi", "*.Xft.dpi"}:
            with suppress(ValueError):
                parsed = float(value.strip())
                if math.isfinite(parsed) and parsed > 0:
                    dpi = parsed
    return dpi


def _env_display_scale() -> float | None:
    for name in ("GDK_SCALE", "QT_SCALE_FACTOR"):
        raw = os.environ.get(name)
        if not raw:
            continue
        with suppress(ValueError):
            parsed = float(raw.strip())
            if math.isfinite(parsed) and parsed > 1.0:
                return parsed
    return None


def _x11_display_scale() -> float:
    resources = _read_x11_resources()
    if resources:
        dpi = _parse_xft_dpi(resources)
        if dpi is not None:
            scale = dpi / _STANDARD_DPI
            if math.isfinite(scale) and scale > 1.0:
                return scale
    env_scale = _env_display_scale()
    if env_scale is not None:
        return env_scale
    return 1.0


def _cursor_position() -> tuple[int, int]:
    if sys.platform == "darwin":
        import Quartz

        place = Quartz.CGEventGetLocation(Quartz.CGEventCreate(None))
        return round(place.x), round(place.y)
    from pynput.mouse import Controller

    x, y = Controller().position
    return round(x), round(y)


def downscale(image: Image.Image, max_side: int = 1280) -> tuple[Image.Image, float]:
    if max_side < 1:
        raise ValueError("max_side must be positive")
    largest = max(image.size)
    factor = min(1.0, max_side / largest)
    if factor == 1.0:
        return image.copy(), factor
    size = tuple(max(1, round(side * factor)) for side in image.size)
    return image.resize(size, Image.Resampling.LANCZOS), factor


def png_bytes(image: Image.Image) -> bytes:
    buffer = BytesIO()
    image.save(buffer, format="PNG", compress_level=1)
    return buffer.getvalue()


def png_base64(image: Image.Image) -> str:
    return base64.b64encode(png_bytes(image)).decode("ascii")


def _open_mss() -> Any:
    factory = getattr(mss, "MSS", None) or mss.mss
    backend = factory()
    if sys.platform == "darwin":
        _fix_rotated(backend.monitors)
    return backend


def _fix_rotated(monitors: list[dict[str, int]]) -> None:
    """Give rotated monitors the size macOS reports.

    mss swaps the width and height of a monitor turned by 90 degrees, so part of it is never
    captured. See https://github.com/BoboTiG/python-mss/pull/623.
    """
    import Quartz

    _, displays, _ = Quartz.CGGetActiveDisplayList(32, None, None)
    bounds = [Quartz.CGDisplayBounds(display) for display in displays or ()]
    sizes = {
        (round(box.origin.x), round(box.origin.y)): (round(box.size.width), round(box.size.height))
        for box in bounds
    }
    for area in monitors[1:]:
        size = sizes.get((area["left"], area["top"]))
        if size is not None:
            area["width"], area["height"] = size


class MSSScreen:
    def __init__(
        self,
        backend: Any | None = None,
        cursor: Callable[[], tuple[int, int]] | None = None,
        monitor: int | None = None,
    ) -> None:
        if monitor is not None and monitor < 1:
            raise ValueError("Monitor must be >= 1")
        enable_dpi_awareness()
        self._backend = backend
        self._cursor = cursor or _cursor_position
        self.pinned_monitor: int | None = monitor
        self._x11_scale: float | None = None

    @property
    def backend(self) -> Any:
        if self._backend is None:
            self._backend = _open_mss()
        return self._backend

    @contextmanager
    def _session(self) -> Iterator[Any]:
        if self._backend is not None:
            yield self._backend
            return
        with _open_mss() as backend:
            yield backend

    def capture(self, monitor: int | None = None) -> Shot:
        with self._session() as backend:
            monitors = backend.monitors
            if monitor is not None:
                selected = monitor
            elif self.pinned_monitor is not None:
                selected = self.pinned_monitor
            else:
                selected = self._monitor_under_cursor(monitors)
            return self._shot(backend, monitors, selected)

    def capture_at(self, place: tuple[int, int]) -> Shot:
        """Capture the monitor that contains a point, in one session."""
        with self._session() as backend:
            monitors = backend.monitors
            if self.pinned_monitor is not None:
                selected = self.pinned_monitor
            else:
                selected = self._monitor_at(place, monitors)
                if selected is None:
                    selected = self._monitor_under_cursor(monitors)
            return self._shot(backend, monitors, selected)

    def _shot(
        self, backend: Any, monitors: list[dict[str, int]], selected: int
    ) -> Shot:
        if len(monitors) < 2:
            raise RuntimeError("No monitor is available for capture")
        if selected < 1 or selected >= len(monitors):
            raise ValueError(f"Monitor must be between 1 and {len(monitors) - 1}")
        area = monitors[selected]
        captured = backend.grab(area)
        image = Image.frombytes(
            "RGB",
            (captured.width, captured.height),
            captured.rgb,
        )
        scale = captured.width / area["width"]
        origin = (round(area["left"] * scale), round(area["top"] * scale))
        display_scale = self._resolve_display_scale(area, scale)
        return Shot(
            image=image,
            monitor=selected,
            origin=origin,
            scale=scale,
            display_scale=display_scale,
        )

    def _resolve_display_scale(self, area: dict[str, int], scale: float) -> float:
        if scale > 1.0 or sys.platform == "darwin":
            return max(1.0, float(scale))
        if sys.platform == "win32":
            return _windows_display_scale(area)
        if self._x11_scale is None:
            self._x11_scale = _x11_display_scale()
        return self._x11_scale

    def monitor_at(self, place: tuple[int, int]) -> int | None:
        """The monitor that contains a point on the desktop, or None when there are no monitors."""
        with self._session() as backend:
            return self._monitor_at(place, backend.monitors)

    @staticmethod
    def _monitor_at(place: tuple[int, int], monitors: list[dict[str, int]]) -> int | None:
        if len(monitors) < 2:
            return None
        x, y = place
        for index, area in enumerate(monitors[1:], start=1):
            if (
                area["left"] <= x < area["left"] + area["width"]
                and area["top"] <= y < area["top"] + area["height"]
            ):
                return index
        return None

    def _monitor_under_cursor(self, monitors: list[dict[str, int]]) -> int:
        try:
            x, y = self._cursor()
        except Exception:
            return 1
        for index, area in enumerate(monitors[1:], start=1):
            if (
                area["left"] <= x < area["left"] + area["width"]
                and area["top"] <= y < area["top"] + area["height"]
            ):
                return index
        return 1


_MONITORS = 16


def _desktop_box(shot: Shot) -> tuple[int, int, int, int]:
    x, y, width, height = (round(side / shot.scale) for side in (*shot.origin, *shot.image.size))
    return x, y, width, height


def _holds(box: tuple[int, int, int, int], place: tuple[int, int]) -> bool:
    x, y, width, height = box
    return x <= place[0] < x + width and y <= place[1] < y + height


def capture_place(screen: Screen, place: tuple[int, int] | None) -> Shot:
    """Capture the monitor that shows a place, for any Screen implementation."""
    pinned = getattr(screen, "pinned_monitor", None)
    if pinned is not None:
        return screen.capture(pinned)
    if place is not None:
        capture_at = getattr(screen, "capture_at", None)
        if callable(capture_at):
            try:
                shot = capture_at(place)
                if isinstance(shot, Shot):
                    return shot
            except (RuntimeError, ValueError):
                pass
        monitor_at = getattr(screen, "monitor_at", None)
        if callable(monitor_at):
            monitor = monitor_at(place)
            if isinstance(monitor, int):
                try:
                    return screen.capture(monitor)
                except (RuntimeError, ValueError):
                    pass
    shot = screen.capture()
    if place is None:
        return shot
    for monitor in range(1, _MONITORS):
        if _holds(_desktop_box(shot), place):
            break
        try:
            shot = screen.capture(monitor)
        except (RuntimeError, ValueError):
            break
    return shot


def capture_for(screen: Screen, window: Window | None) -> Shot:
    """Take a picture of the monitor that shows this window.

    The configured monitor still pins capture; without a pin the active window decides, not the
    pointer, so a task on another screen gets the right picture.
    """
    if window is None:
        return capture_place(screen, None)
    x, y, width, height = window.box
    return capture_place(screen, (x + width // 2, y + height // 2))


def active_window() -> WindowInfo:
    """Return the window to work in: the front one that is neither localdive nor its terminal."""
    try:
        window = make_windows().target()
    except Exception:
        window = None
    return WindowInfo() if window is None else WindowInfo(title=window.title, app=window.app)


enable_dpi_awareness()
