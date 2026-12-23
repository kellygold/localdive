import base64
import ctypes
import sys
from contextlib import contextmanager
from io import BytesIO
from types import ModuleType, SimpleNamespace
from typing import Any

import pytest
from PIL import Image

from localdive.grounding.answer import point_from
from localdive.grounding.grounder import close_up
from localdive.interfaces import Shot
from localdive.perception import screen
from localdive.perception.screen import (
    MSSScreen,
    capture_for,
    capture_place,
    downscale,
    png_base64,
)
from localdive.perception.windows import NoWindows, Window


class FakeCapture:
    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        self.rgb = b"\xff" * width * height * 3


class FakeMSS:
    def __init__(
        self,
        monitors: list[dict[str, int]] | None = None,
        scale: float = 2.0,
    ) -> None:
        self.monitors = monitors or [
            {"left": 0, "top": 0, "width": 3840, "height": 1080},
            {"left": 0, "top": 0, "width": 1920, "height": 1080},
            {"left": 1920, "top": 0, "width": 1920, "height": 1080},
        ]
        self.scale = scale
        self.grabbed: dict[str, int] | None = None

    def grab(self, area: dict[str, int]) -> FakeCapture:
        self.grabbed = area
        return FakeCapture(round(area["width"] * self.scale), round(area["height"] * self.scale))


def test_macos_cursor_position_does_not_use_pynput(monkeypatch: pytest.MonkeyPatch) -> None:
    quartz = ModuleType("Quartz")
    quartz.CGEventCreate = lambda source: object()
    quartz.CGEventGetLocation = lambda event: SimpleNamespace(x=123.4, y=567.6)
    pynput_mouse = ModuleType("pynput.mouse")

    def controller() -> None:
        raise AssertionError("pynput takes keyboard focus on macOS")

    pynput_mouse.Controller = controller
    monkeypatch.setattr(screen.sys, "platform", "darwin")
    monkeypatch.setitem(sys.modules, "Quartz", quartz)
    monkeypatch.setitem(sys.modules, "pynput.mouse", pynput_mouse)

    assert screen._cursor_position() == (123, 568)


def test_rotated_mac_monitor_gets_the_size_macos_reports(monkeypatch: pytest.MonkeyPatch) -> None:
    def bounds(x: int, y: int, width: int, height: int) -> SimpleNamespace:
        return SimpleNamespace(
            origin=SimpleNamespace(x=x, y=y), size=SimpleNamespace(width=width, height=height)
        )

    displays = {7: bounds(0, 0, 1440, 2560), 8: bounds(-1440, 0, 1440, 2560)}
    quartz = ModuleType("Quartz")
    quartz.CGGetActiveDisplayList = lambda *_: (0, tuple(displays), len(displays))
    quartz.CGDisplayBounds = displays.__getitem__
    backend = SimpleNamespace(
        monitors=[
            {"left": -1440, "top": 0, "width": 2880, "height": 2560},
            {"left": 0, "top": 0, "width": 1440, "height": 2560},
            {"left": -1440, "top": 0, "width": 2560, "height": 1440},
        ]
    )
    monkeypatch.setattr(screen.sys, "platform", "darwin")
    monkeypatch.setitem(sys.modules, "Quartz", quartz)
    monkeypatch.setattr(screen.mss, "MSS", lambda: backend, raising=False)

    assert screen._open_mss().monitors == [
        {"left": -1440, "top": 0, "width": 2880, "height": 2560},
        {"left": 0, "top": 0, "width": 1440, "height": 2560},
        {"left": -1440, "top": 0, "width": 1440, "height": 2560},
    ]


def test_capture_monitor_under_cursor_with_retina_scale() -> None:
    backend = FakeMSS()
    shot = MSSScreen(backend=backend, cursor=lambda: (2000, 100)).capture()

    assert shot.monitor == 2
    assert shot.origin == (3840, 0)
    assert shot.scale == 2.0
    assert shot.image.size == (3840, 2160)
    assert backend.grabbed == backend.monitors[2]


def test_capture_specific_monitor_and_invalid_monitor() -> None:
    backend = FakeMSS()
    screen_client = MSSScreen(backend=backend, cursor=lambda: (0, 0))

    assert screen_client.capture(1).origin == (0, 0)
    with pytest.raises(ValueError, match="Monitor"):
        screen_client.capture(3)


def test_capture_for_chooses_the_monitor_of_the_window() -> None:
    backend = FakeMSS()
    client = MSSScreen(backend=backend, cursor=lambda: (0, 0))
    window = Window(1, "Letter", "Editor", 1, box=(2000, 100, 500, 400))

    assert client.monitor_at((2000, 100)) == 2
    assert client.monitor_at((100, 100)) == 1
    assert capture_for(client, window).monitor == 2

    pinned = MSSScreen(backend=backend, cursor=lambda: (0, 0), monitor=1)
    assert capture_for(pinned, window).monitor == 1


class CountingMSS(MSSScreen):
    """Counts how many mss sessions a capture opens."""

    def __init__(self, backend: FakeMSS) -> None:
        super().__init__(backend=backend, cursor=lambda: (0, 0))
        self.sessions = 0

    @contextmanager
    def _session(self) -> Any:
        self.sessions += 1
        with super()._session() as backend:
            yield backend


def test_capture_at_uses_one_mss_session() -> None:
    client = CountingMSS(FakeMSS())

    shot = client.capture_at((2000, 100))

    assert shot.monitor == 2
    assert client.sessions == 1


def test_capture_place_works_for_screens_without_monitor_at() -> None:
    class GenericScreen:
        pinned_monitor = None

        def __init__(self) -> None:
            self.requested: list[int | None] = []

        def capture(self, monitor: int | None = None) -> Shot:
            self.requested.append(monitor)
            if monitor == 2:
                return Shot(Image.new("RGB", (1920, 1080), "white"), 2, (1920, 0), 1.0)
            return Shot(Image.new("RGB", (1920, 1080), "white"), 1, (0, 0), 1.0)

    client = GenericScreen()

    shot = capture_place(client, (2000, 100))

    assert shot.monitor == 2
    assert client.requested == [None, 1, 2]


def test_downscale_returns_model_coordinate_factor() -> None:
    source = Image.new("RGB", (2000, 1000))
    scaled, factor = downscale(source, 1000)

    assert scaled.size == (1000, 500)
    assert factor == 0.5
    assert downscale(scaled, 1000)[1] == 1.0


def test_png_base64_round_trip() -> None:
    encoded = png_base64(Image.new("RGB", (2, 3), "blue"))
    decoded = Image.open(BytesIO(base64.b64decode(encoded)))

    assert decoded.size == (2, 3)
    assert decoded.format == "PNG"


def test_active_window_is_the_window_to_work_in(monkeypatch: pytest.MonkeyPatch) -> None:
    class FakeWindows:
        def target(self) -> Window | None:
            return Window(7, "Letter", "Editor", 12)

    monkeypatch.setattr(screen, "make_windows", FakeWindows)

    assert screen.active_window() == screen.WindowInfo(title="Letter", app="Editor")


def test_active_window_is_empty_when_no_window_can_be_read(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class LostDisplay:
        def target(self) -> Window | None:
            raise OSError("the connection was lost")

    monkeypatch.setattr(screen, "make_windows", lambda: NoWindows("no display"))
    assert screen.active_window() == screen.WindowInfo()

    monkeypatch.setattr(screen, "make_windows", LostDisplay)
    assert screen.active_window() == screen.WindowInfo()


def test_enable_dpi_awareness_calls_shcore_on_windows_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls: list[int] = []
    windll = SimpleNamespace(shcore=SimpleNamespace(SetProcessDpiAwareness=calls.append))
    monkeypatch.setattr(ctypes, "windll", windll, raising=False)

    monkeypatch.setattr(screen.sys, "platform", "linux")
    screen.enable_dpi_awareness()
    assert calls == []

    monkeypatch.setattr(screen.sys, "platform", "win32")
    screen.enable_dpi_awareness()
    assert calls == [2]


def test_enable_dpi_awareness_ignores_missing_or_denied_shcore(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def denied(_level: int) -> None:
        raise OSError("already set")

    monkeypatch.setattr(screen.sys, "platform", "win32")
    monkeypatch.setattr(
        ctypes,
        "windll",
        SimpleNamespace(shcore=SimpleNamespace(SetProcessDpiAwareness=denied)),
        raising=False,
    )
    screen.enable_dpi_awareness()

    monkeypatch.setattr(ctypes, "windll", SimpleNamespace(), raising=False)
    screen.enable_dpi_awareness()


def test_windows_dpi_aware_capture_reports_scale_one(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[int] = []
    monkeypatch.setattr(screen.sys, "platform", "win32")
    monkeypatch.setattr(
        ctypes,
        "windll",
        SimpleNamespace(shcore=SimpleNamespace(SetProcessDpiAwareness=calls.append)),
        raising=False,
    )
    backend = FakeMSS(
        monitors=[
            {"left": 0, "top": 0, "width": 2560, "height": 1440},
            {"left": 0, "top": 0, "width": 2560, "height": 1440},
        ],
        scale=1.0,
    )

    shot = MSSScreen(backend=backend, cursor=lambda: (1280, 720)).capture()

    assert calls == [2]
    assert shot.monitor == 1
    assert shot.scale == 1.0
    assert shot.origin == (0, 0)
    assert shot.image.size == (2560, 1440)


@pytest.mark.parametrize(
    ("scale", "expected_origin", "expected_size"),
    [
        (1.0, (-1920, 161), (1920, 1080)),
        (2.0, (-3840, 322), (3840, 2160)),
        (1.5, (-2880, 242), (2880, 1620)),
    ],
)
def test_capture_negative_origin_monitor_left_of_primary(
    scale: float,
    expected_origin: tuple[int, int],
    expected_size: tuple[int, int],
) -> None:
    monitors = [
        {"left": -1920, "top": 0, "width": 4480, "height": 1440},
        {"left": 0, "top": 0, "width": 2560, "height": 1440},
        {"left": -1920, "top": 161, "width": 1920, "height": 1080},
    ]
    backend = FakeMSS(monitors=monitors, scale=scale)

    shot = MSSScreen(backend=backend, cursor=lambda: (-960, 701)).capture()

    assert shot.monitor == 2
    assert shot.scale == scale
    assert shot.origin == expected_origin
    assert shot.image.size == expected_size
    assert backend.grabbed == monitors[2]

    center = point_from('{"x": 500, "y": 500}', shot, (1280, 720))
    assert center.found
    assert (center.x, center.y) == (-960, 701)

    cropped = close_up(shot, (-1600, 261, 800, 600))
    assert cropped is not None
    crop_center = point_from('{"x": 500, "y": 500}', cropped, (800, 600))
    assert (crop_center.x, crop_center.y) == (-1200, 561)


def test_negative_origin_cursor_boundaries_and_fallback() -> None:
    monitors = [
        {"left": -1920, "top": 0, "width": 4480, "height": 1440},
        {"left": 0, "top": 0, "width": 2560, "height": 1440},
        {"left": -1920, "top": 161, "width": 1920, "height": 1080},
    ]
    backend = FakeMSS(monitors=monitors, scale=1.0)

    # Left-top edge of the left monitor is inclusive; x == 0 belongs to the primary monitor.
    assert MSSScreen(backend=backend, cursor=lambda: (-1920, 161)).capture().monitor == 2
    assert MSSScreen(backend=backend, cursor=lambda: (-1, 1240)).capture().monitor == 2
    assert MSSScreen(backend=backend, cursor=lambda: (0, 161)).capture().monitor == 1
    # Cursor in a vertical dead zone above the shorter left monitor falls back to monitor 1.
    assert MSSScreen(backend=backend, cursor=lambda: (-500, 50)).capture().monitor == 1

    # A cursor read failure (for example on a secure desktop) also falls back to monitor 1.
    def broken_cursor() -> tuple[int, int]:
        raise OSError("cursor unavailable")

    assert MSSScreen(backend=backend, cursor=broken_cursor).capture().monitor == 1


@pytest.mark.parametrize(
    ("scale", "expected_origin", "expected_size"),
    [
        (1.0, (2560, -240), (1080, 1920)),
        (2.0, (5120, -480), (2160, 3840)),
    ],
)
def test_capture_rotated_portrait_monitor_metadata(
    scale: float,
    expected_origin: tuple[int, int],
    expected_size: tuple[int, int],
) -> None:
    monitors = [
        {"left": 0, "top": -240, "width": 3640, "height": 1920},
        {"left": 0, "top": 0, "width": 2560, "height": 1440},
        {"left": 2560, "top": -240, "width": 1080, "height": 1920},
    ]
    backend = FakeMSS(monitors=monitors, scale=scale)

    shot = MSSScreen(backend=backend, cursor=lambda: (3100, 720)).capture()

    assert shot.monitor == 2
    assert shot.scale == scale
    assert shot.origin == expected_origin
    assert shot.image.size == expected_size

    resized, factor = downscale(shot.image, max_side=1280)
    assert resized.size == (720, 1280)
    assert factor == pytest.approx(1280 / expected_size[1])

    center = point_from('{"x": 500, "y": 500}', shot, resized.size)
    assert center.found
    assert (center.x, center.y) == (3100, 720)


def test_capture_raises_when_no_monitor_is_available() -> None:
    backend = FakeMSS(monitors=[{"left": 0, "top": 0, "width": 0, "height": 0}], scale=1.0)
    with pytest.raises(RuntimeError, match="No monitor"):
        MSSScreen(backend=backend, cursor=lambda: (0, 0)).capture()


def test_default_capture_opens_and_closes_fresh_mss_per_thread(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import threading

    opened: list[int] = []
    closed: list[int] = []

    class ThreadBoundMSS(FakeMSS):
        def __init__(self) -> None:
            super().__init__(scale=1.0)
            self.owner = threading.get_ident()
            opened.append(self.owner)

        def __enter__(self) -> "ThreadBoundMSS":
            return self

        def __exit__(self, *args: object) -> None:
            closed.append(self.owner)

        def grab(self, area: dict[str, int]) -> FakeCapture:
            if threading.get_ident() != self.owner:
                raise RuntimeError("Windows graphics function failed: BitBlt")
            return super().grab(area)

    monkeypatch.setattr(screen, "_open_mss", ThreadBoundMSS)
    screen_client = MSSScreen(cursor=lambda: (100, 100))

    results: list[int] = []
    for _ in range(2):
        worker = threading.Thread(target=lambda: results.append(screen_client.capture().monitor))
        worker.start()
        worker.join()

    assert results == [1, 1]
    assert len(opened) == 2
    assert closed == opened
    assert screen_client._backend is None


def test_injected_backend_is_reused_without_closing() -> None:
    closed = False

    class CountingMSS(FakeMSS):
        def __exit__(self, *args: object) -> None:
            nonlocal closed
            closed = True

    backend = CountingMSS(scale=1.0)
    screen_client = MSSScreen(backend=backend, cursor=lambda: (100, 100))
    assert screen_client.capture().monitor == 1
    assert screen_client.capture().monitor == 1
    assert not closed


def test_pinned_monitor_applies_to_fresh_mss_sessions(monkeypatch: pytest.MonkeyPatch) -> None:
    monitors = [
        {"left": -1920, "top": 0, "width": 4480, "height": 1440},
        {"left": 0, "top": 0, "width": 2560, "height": 1440},
        {"left": -1920, "top": 161, "width": 1920, "height": 1080},
    ]

    class SessionMSS(FakeMSS):
        def __init__(self) -> None:
            super().__init__(monitors=monitors, scale=1.0)

        def __enter__(self) -> "SessionMSS":
            return self

        def __exit__(self, *args: object) -> None:
            pass

    monkeypatch.setattr(screen, "_open_mss", SessionMSS)
    shot = MSSScreen(cursor=lambda: (1280, 720), monitor=2).capture()
    assert shot.monitor == 2
    assert shot.origin == (-1920, 161)


def test_pinned_monitor_ignores_cursor_and_stays_locked_in_finder() -> None:
    from localdive.agent.finder import Finder
    from localdive.api import Runtime
    from localdive.config import profile_config
    from localdive.events import EventBus
    from localdive.interfaces import Point
    from localdive.perception.windows import NoWindows
    from localdive.safety.killswitch import KillSwitch

    monitors = [
        {"left": -1920, "top": 0, "width": 4480, "height": 1440},
        {"left": 0, "top": 0, "width": 2560, "height": 1440},
        {"left": -1920, "top": 161, "width": 1920, "height": 1080},
    ]
    backend = FakeMSS(monitors=monitors, scale=1.0)
    # Cursor is on monitor 1 (1280, 720), but screen is pinned to monitor 2.
    screen = MSSScreen(backend=backend, cursor=lambda: (1280, 720), monitor=2)
    shot = screen.capture()
    assert shot.monitor == 2
    assert shot.origin == (-1920, 161)

    with pytest.raises(ValueError, match=">= 1"):
        MSSScreen(backend=backend, monitor=0)

    class StubElements:
        def snapshot(self, *args: object, **kwargs: object) -> object:
            raise AssertionError("not called")

    class StubEyes:
        def locate(self, *args: object, **kwargs: object) -> Point:
            return Point(0, 0, found=False)

    finder = Finder(
        screen,
        StubElements(),  # type: ignore[arg-type]
        NoWindows("none"),
        StubEyes(),  # type: ignore[arg-type]
        stop=KillSwitch(),
        bus=EventBus(),
        clear_ring=lambda: None,
    )
    # Aiming at a coordinate on monitor 1 must remain strictly on pinned monitor 2.
    aimed = finder._aim((1280, 720))
    assert aimed.monitor == 2
    assert finder.capture().monitor == 2

    cfg = profile_config("tiny")
    assert cfg["monitor"] == 0
    cfg["monitor"] = 2
    rt = Runtime(cfg)
    assert isinstance(rt.screen, MSSScreen)
    assert rt.screen.pinned_monitor == 2


def test_windows_monitor_dpi_detection_and_close_up_preserves_display_scale(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    seen_rects: list[tuple[int, int, int, int]] = []
    dpi_by_handle = {101: 144, 202: 192}

    def monitor_from_rect(rect_ref: object, flags: int) -> int:
        rect = rect_ref._obj  # type: ignore[attr-defined]
        assert flags == 2
        seen_rects.append((rect.left, rect.top, rect.right, rect.bottom))
        return 202 if rect.left < 0 else 101

    def get_dpi_for_monitor(handle: int, dpi_type: int, x_ref: object, y_ref: object) -> int:
        assert dpi_type == 0
        dpi = dpi_by_handle[handle]
        x_ref._obj.value = dpi  # type: ignore[attr-defined]
        y_ref._obj.value = dpi  # type: ignore[attr-defined]
        return 0

    def fake_windll(name: str) -> object:
        if name == "user32":
            return SimpleNamespace(MonitorFromRect=monitor_from_rect)
        if name == "shcore":
            return SimpleNamespace(GetDpiForMonitor=get_dpi_for_monitor)
        raise OSError(f"unexpected dll {name}")

    monkeypatch.setattr(screen.sys, "platform", "win32")
    monkeypatch.setattr(
        ctypes,
        "windll",
        SimpleNamespace(shcore=SimpleNamespace(SetProcessDpiAwareness=lambda _lvl: None)),
        raising=False,
    )
    monkeypatch.setattr(ctypes, "WinDLL", fake_windll, raising=False)

    monitors = [
        {"left": -1920, "top": 0, "width": 4480, "height": 1440},
        {"left": 0, "top": 0, "width": 2560, "height": 1440},
        {"left": -1920, "top": 160, "width": 1920, "height": 1200},
    ]
    backend = FakeMSS(monitors=monitors, scale=1.0)
    client = MSSScreen(backend=backend, cursor=lambda: (100, 100))

    primary_shot = client.capture(1)
    assert primary_shot.scale == 1.0
    assert primary_shot.display_scale == 1.5

    left_shot = client.capture(2)
    assert left_shot.scale == 1.0
    assert left_shot.display_scale == 2.0
    assert seen_rects == [(0, 0, 2560, 1440), (-1920, 160, 0, 1360)]

    cropped = close_up(left_shot, (-1600, 260, 800, 600))
    assert cropped is not None
    assert cropped.scale == 1.0
    assert cropped.display_scale == 2.0


@pytest.mark.parametrize(
    "case",
    ["no_windll", "load_error", "null_monitor", "bad_hresult", "zero_dpi"],
)
def test_windows_monitor_dpi_fallback_to_one(
    monkeypatch: pytest.MonkeyPatch,
    case: str,
) -> None:
    monkeypatch.setattr(screen.sys, "platform", "win32")
    monkeypatch.setattr(
        ctypes,
        "windll",
        SimpleNamespace(shcore=SimpleNamespace(SetProcessDpiAwareness=lambda _lvl: None)),
        raising=False,
    )

    if case == "no_windll":
        monkeypatch.setattr(ctypes, "WinDLL", None, raising=False)
    elif case == "load_error":

        def broken_windll(_name: str) -> object:
            raise OSError("shcore unavailable")

        monkeypatch.setattr(ctypes, "WinDLL", broken_windll, raising=False)
    else:

        def monitor_from_rect(_rect_ref: object, _flags: int) -> int:
            return 0 if case == "null_monitor" else 101

        def get_dpi_for_monitor(_h: int, _t: int, x_ref: object, y_ref: object) -> int:
            if case == "bad_hresult":
                return -2147024891
            if case == "zero_dpi":
                x_ref._obj.value = 0  # type: ignore[attr-defined]
                y_ref._obj.value = 0  # type: ignore[attr-defined]
            return 0

        def fake_windll(name: str) -> object:
            if name == "user32":
                return SimpleNamespace(MonitorFromRect=monitor_from_rect)
            return SimpleNamespace(GetDpiForMonitor=get_dpi_for_monitor)

        monkeypatch.setattr(ctypes, "WinDLL", fake_windll, raising=False)

    backend = FakeMSS(scale=1.0)
    shot = MSSScreen(backend=backend, cursor=lambda: (100, 100)).capture(1)
    assert shot.scale == 1.0
    assert shot.display_scale == 1.0


def test_x11_display_scale_reads_xft_dpi_from_xlib(monkeypatch: pytest.MonkeyPatch) -> None:
    opens = 0
    closed = 0

    class FakeRoot:
        def get_full_property(self, prop: object, prop_type: object) -> object:
            assert prop == "RESOURCE_MANAGER"
            assert prop_type == "STRING"
            return SimpleNamespace(value=b"Xcursor.size:\t48\nXft.dpi:\t192\n")

    class FakeDisplay:
        def __init__(self) -> None:
            nonlocal opens
            opens += 1

        def screen(self) -> object:
            return SimpleNamespace(root=FakeRoot())

        def close(self) -> None:
            nonlocal closed
            closed += 1

    fake_xlib = ModuleType("Xlib")
    fake_xlib.Xatom = SimpleNamespace(RESOURCE_MANAGER="RESOURCE_MANAGER", STRING="STRING")  # type: ignore[attr-defined]
    fake_xlib.display = SimpleNamespace(Display=FakeDisplay)  # type: ignore[attr-defined]

    monkeypatch.setattr(screen.sys, "platform", "linux")
    monkeypatch.setenv("DISPLAY", ":0")
    monkeypatch.delenv("GDK_SCALE", raising=False)
    monkeypatch.delenv("QT_SCALE_FACTOR", raising=False)
    monkeypatch.setitem(sys.modules, "Xlib", fake_xlib)

    backend = FakeMSS(scale=1.0)
    client = MSSScreen(backend=backend, cursor=lambda: (100, 100))
    first = client.capture(1)
    second = client.capture(1)

    assert opens == 1
    assert closed == 1
    assert first.scale == 1.0
    assert first.display_scale == 2.0
    assert second.display_scale == 2.0


def test_x11_display_scale_xrdb_env_and_fallback(monkeypatch: pytest.MonkeyPatch) -> None:
    class BrokenDisplay:
        def __init__(self) -> None:
            raise OSError("cannot open display")

    fake_xlib = ModuleType("Xlib")
    fake_xlib.Xatom = SimpleNamespace(RESOURCE_MANAGER=1, STRING=2)  # type: ignore[attr-defined]
    fake_xlib.display = SimpleNamespace(Display=BrokenDisplay)  # type: ignore[attr-defined]

    monkeypatch.setattr(screen.sys, "platform", "linux")
    monkeypatch.setitem(sys.modules, "Xlib", fake_xlib)
    monkeypatch.setenv("DISPLAY", ":0")
    monkeypatch.delenv("GDK_SCALE", raising=False)
    monkeypatch.delenv("QT_SCALE_FACTOR", raising=False)

    backend = FakeMSS(scale=1.0)

    def capture_once() -> float:
        return MSSScreen(backend=backend, cursor=lambda: (100, 100)).capture(1).display_scale

    # Falls back to xrdb -query and ignores commented lines.
    monkeypatch.setattr(
        screen.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0,
            stdout="! Xft.dpi: 288\nXft.dpi:\t144\n",
        ),
    )
    assert capture_once() == 1.5

    # Xft.dpi=192 plus GDK_SCALE=2 must not double-scale to 4.0.
    monkeypatch.setenv("GDK_SCALE", "2")
    monkeypatch.setattr(
        screen.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout="Xft.dpi:\t192\n"),
    )
    assert capture_once() == 2.0

    # Default Xft.dpi=96 falls back to GDK_SCALE=2.
    monkeypatch.setattr(
        screen.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout="Xft.dpi:\t96\n"),
    )
    assert capture_once() == 2.0

    # GDK_SCALE=1 skips to QT_SCALE_FACTOR=1.5 when DISPLAY is unset.
    monkeypatch.delenv("DISPLAY", raising=False)
    monkeypatch.setenv("GDK_SCALE", "1")
    monkeypatch.setenv("QT_SCALE_FACTOR", "1.5")
    assert capture_once() == 1.5

    # Invalid Xft.dpi and missing xrdb/env vars fall back cleanly to 1.0.
    monkeypatch.delenv("GDK_SCALE", raising=False)
    monkeypatch.delenv("QT_SCALE_FACTOR", raising=False)
    assert capture_once() == 1.0

    monkeypatch.setenv("DISPLAY", ":0")
    monkeypatch.setattr(
        screen.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(returncode=0, stdout="Xft.dpi: bogus\n"),
    )
    assert capture_once() == 1.0

    def missing_xrdb(*args: object, **kwargs: object) -> object:
        raise FileNotFoundError("xrdb")

    monkeypatch.setattr(screen.subprocess, "run", missing_xrdb)
    assert capture_once() == 1.0


def test_macos_display_scale_matches_backing_scale(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(screen.sys, "platform", "darwin")
    retina = MSSScreen(backend=FakeMSS(scale=2.0), cursor=lambda: (100, 100)).capture(1)
    standard = MSSScreen(backend=FakeMSS(scale=1.0), cursor=lambda: (100, 100)).capture(1)

    assert retina.scale == 2.0
    assert retina.display_scale == 2.0
    assert standard.scale == 1.0
    assert standard.display_scale == 1.0
