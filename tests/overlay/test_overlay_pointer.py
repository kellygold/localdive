import sys
import time
from collections.abc import Callable, Iterable, Iterator
from types import SimpleNamespace

import pytest
from PySide6.QtCore import QAbstractAnimation, QPoint, QPointF, QRect, Qt, QVariantAnimation
from PySide6.QtGui import QGuiApplication, QPolygonF
from PySide6.QtTest import QTest

from localdive import cli
from localdive.interfaces import Point
from localdive.overlay import theme
from localdive.overlay.pointer import PointerLayer, PointerOverlay, exclude_from_capture


class FakeScreen:
    def __init__(self, name: str, geometry: QRect, dpr: float = 1.0) -> None:
        self._name = name
        self._geometry = QRect(geometry)
        self._dpr = dpr

    def name(self) -> str:
        return self._name

    def geometry(self) -> QRect:
        return QRect(self._geometry)

    def devicePixelRatio(self) -> float:
        return self._dpr


@pytest.fixture
def screens() -> list[FakeScreen]:
    return [
        FakeScreen("left", QRect(0, 0, 400, 240)),
        FakeScreen("right", QRect(400, 0, 400, 240), 2.0),
    ]


@pytest.fixture
def overlay(qapp, backdrop, screens) -> PointerOverlay:
    theme.set_reduced_motion(True)
    result = PointerOverlay(screens=screens, parent=backdrop)
    yield result
    theme.set_reduced_motion(None)


def test_global_physical_points_route_across_two_hidpi_screens(overlay: PointerOverlay) -> None:
    layer = overlay.show_point(800, 120, "Send")

    assert layer is overlay.layers[1]
    assert layer.screen_name == "right"
    assert layer.device_pixel_ratio == 2.0
    assert layer.global_geometry == QRect(400, 0, 800, 480)
    assert layer._ring == QPoint(200, 60)
    assert layer.geometry() == QRect(400, 0, 400, 240)


def test_macos_points_are_not_divided_by_the_retina_ratio(qapp, backdrop, monkeypatch) -> None:
    monkeypatch.setattr(QGuiApplication, "platformName", staticmethod(lambda: "cocoa"))
    layer = PointerLayer(FakeScreen("retina", QRect(0, 0, 400, 240), 2.0), parent=backdrop)

    assert layer.device_pixel_ratio == 2.0
    assert layer.global_geometry == QRect(0, 0, 400, 240)
    assert layer.to_local(100, 100) == QPoint(100, 100)
    assert layer.to_local_rect((100, 100, 140, 120)) == QRect(QPoint(100, 100), QPoint(140, 120))


def test_macos_points_reach_the_retina_screen_they_are_on(qapp, backdrop, monkeypatch) -> None:
    """Bounds in physical pixels would let the first screen take points of the one beside it."""
    monkeypatch.setattr(QGuiApplication, "platformName", staticmethod(lambda: "cocoa"))
    screens = [
        FakeScreen("middle", QRect(0, 0, 400, 240), 2.0),
        FakeScreen("left", QRect(-400, 0, 400, 240), 2.0),
        FakeScreen("right", QRect(400, 0, 400, 240), 2.0),
    ]
    overlay = PointerOverlay(screens=screens, parent=backdrop)

    for x, name in [(200, "middle"), (-200, "left"), (600, "right")]:
        layer = overlay.layer_for(x, 120)
        assert layer is not None
        assert layer.screen_name == name
        assert layer.to_local(x, 120) == QPoint(200, 120)


def test_pointer_clears_the_previous_screen(overlay: PointerOverlay) -> None:
    left = overlay.show_point(100, 100, "First")
    right = overlay.show_point(800, 120, "Second")

    assert left is not None and right is not None
    assert left._ring is None
    assert not left.isVisible()
    assert right.isVisible()


def test_box_is_a_position_and_a_size(overlay: PointerOverlay) -> None:
    """Point.box is x, y, width, height. Read as two corners, this one lands on the left screen."""
    layer = overlay.show_box((500, 100, 40, 20), "Send")

    assert layer is overlay.layers[1]
    assert layer._box == QRect(QPoint(50, 50), QPoint(70, 60))


def test_pointer_hide_clears_every_layer(overlay: PointerOverlay) -> None:
    overlay.show_point(800, 120, "Send")
    overlay.hide()

    assert all(layer._ring is None and not layer.isVisible() for layer in overlay.layers)


def test_layer_is_click_through_and_paints_the_ring(qapp, backdrop, screens) -> None:
    layer = PointerLayer(screens[0], parent=backdrop)
    layer.show_point(100, 100, "Send")
    image = layer.grab().toImage()

    assert layer.testAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
    assert image.pixelColor(100 - theme.RING_RADIUS, 100).alpha() > 0
    assert image.pixelColor(5, 200).alpha() == 0


@pytest.mark.parametrize(
    ("platform", "bypasses"), [("xcb", True), ("windows", False), ("cocoa", False)]
)
def test_layer_has_no_window_manager_frame_on_x11(
    qapp, screens, monkeypatch, platform, bypasses
) -> None:
    """openbox and xfwm4 put a frame around a managed window, and that frame takes the clicks."""
    monkeypatch.setattr(QGuiApplication, "platformName", staticmethod(lambda: platform))
    flags = PointerLayer(screens[0]).windowFlags()

    assert bool(flags & Qt.WindowType.BypassWindowManagerHint) is bypasses
    assert flags & Qt.WindowType.WindowTransparentForInput


@pytest.mark.parametrize(("platform", "raises"), [("xcb", 2), ("windows", 0), ("cocoa", 0)])
def test_every_mark_comes_to_the_front_on_x11_only(
    qapp, screens, monkeypatch, platform, raises
) -> None:
    """Nothing else keeps an unmanaged window on top. On macOS raising would take the focus."""
    monkeypatch.setattr(QGuiApplication, "platformName", staticmethod(lambda: platform))
    # The faked platform name would send the offscreen window id to the native capture API.
    monkeypatch.setattr("localdive.overlay.pointer.exclude_from_capture", lambda widget: False)
    raised: list[bool] = []
    monkeypatch.setattr(PointerLayer, "raise_", lambda self: raised.append(self.isVisible()))
    layer = PointerLayer(screens[0])
    layer.show_point(100, 100, "Send")
    layer.show_point(200, 100, "Save")
    layer.clear()

    assert raised == [True] * raises


def test_pointer_callout_prefers_the_reading_start_side(qapp, backdrop, screens) -> None:
    layer = PointerLayer(screens[0], parent=backdrop)
    anchor = QPoint(200, 120)

    ltr_box, _ = layer._callout_geometry(anchor, "Send")
    layer.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
    rtl_box, _ = layer._callout_geometry(anchor, "إرسال")

    assert ltr_box.left() > anchor.x()
    assert rtl_box.right() < anchor.x()


@pytest.fixture
def motion() -> Iterator[None]:
    """Run the animations. The overlay fixture switches them off."""
    theme.set_reduced_motion(False)
    yield
    theme.set_reduced_motion(None)


@pytest.fixture
def reduced_motion() -> Iterator[None]:
    theme.set_reduced_motion(True)
    yield
    theme.set_reduced_motion(None)


def wait_for(condition: Callable[[], bool], timeout_ms: int, message: str) -> None:
    deadline = time.monotonic() + timeout_ms / 1000
    while not condition():
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            pytest.fail(message)
        QTest.qWait(min(10, max(1, int(remaining * 1000))))


def _is_between(point: QPointF, start: QPoint, target: QPoint) -> bool:
    return start.x() < point.x() < target.x() and start.y() < point.y() < target.y()


def _pause_glide(layer: PointerLayer) -> QVariantAnimation:
    """Pause the running glide before the event loop can move it, so the test owns its time."""
    glide = layer._glide
    assert glide is not None
    glide.pause()
    assert glide.currentTime() == 0
    return glide


def _ghost_at_glide_times(layer: PointerLayer, times: Iterable[int]) -> list[QPointF]:
    """The ghost position with the paused glide scrubbed to each time in milliseconds."""
    glide = layer._glide
    assert glide is not None
    positions = []
    for t in times:
        glide.setCurrentTime(t)
        positions.append(QPointF(layer._ghost))
    return positions


def _finish_glide(layer: PointerLayer) -> None:
    """Drive the paused glide to its end, firing the same finished signals as a real finish."""
    glide = layer._glide
    assert glide is not None
    glide.setCurrentTime(glide.totalDuration())
    assert glide.state() is QAbstractAnimation.State.Stopped


def test_ghost_glides_from_its_start_towards_its_target(qapp, backdrop, screens, motion) -> None:
    layer = PointerLayer(screens[0], parent=backdrop)
    start, target = QPoint(40, 60), QPoint(340, 180)
    layer.glide_to(start.x(), start.y(), 0)
    layer.glide_to(target.x(), target.y(), 120)
    _pause_glide(layer)
    path = _ghost_at_glide_times(layer, range(1, 120))

    assert all(_is_between(p, start, target) for p in path), (len(path), path[0], path[-1])


def test_ghost_ends_on_its_target_before_it_reports_that_it_finished(
    qapp, backdrop, screens, motion
) -> None:
    layer = PointerLayer(screens[0], parent=backdrop)
    finished: list[QPointF] = []
    layer.glide_finished.connect(lambda: finished.append(QPointF(layer._ghost)))
    layer.glide_to(340, 180, 120)
    _pause_glide(layer)
    (midway,) = _ghost_at_glide_times(layer, [60])
    assert midway != QPointF(340, 180)
    _finish_glide(layer)

    assert layer._ghost == QPointF(340, 180)
    assert finished == [QPointF(340, 180)]


def test_glide_started_midway_picks_the_ghost_up_where_it_is(
    qapp, backdrop, screens, motion
) -> None:
    layer = PointerLayer(screens[0], parent=backdrop)
    start, target, detour = QPoint(40, 60), QPoint(340, 180), QPoint(60, 200)
    layer.glide_to(start.x(), start.y(), 0)
    layer.glide_to(target.x(), target.y(), 120)
    _pause_glide(layer)
    (partway,) = _ghost_at_glide_times(layer, [60])
    assert _is_between(partway, start, target)

    layer.glide_to(detour.x(), detour.y(), 120)

    assert layer._ghost == partway
    _pause_glide(layer)
    path = _ghost_at_glide_times(layer, range(1, 120))
    assert all(
        min(partway.x(), detour.x()) <= p.x() <= max(partway.x(), detour.x())
        and partway.y() <= p.y() <= detour.y()
        for p in path
    ), path
    _finish_glide(layer)
    assert layer._ghost == QPointF(detour)


def test_glide_started_right_after_a_finished_one_keeps_the_ghost_visible(
    qapp, backdrop, screens, motion
) -> None:
    fade_out_ms = theme.GHOST_LINGER_MS + theme.GHOST_FADE_MS
    layer = PointerLayer(screens[0], parent=backdrop)
    layer.glide_to(340, 180, 120)
    _pause_glide(layer)
    _finish_glide(layer)
    layer.glide_to(40, 60, fade_out_ms + 100)
    glide = _pause_glide(layer)

    # A linger still running from the previous glide would fire and finish its fade
    # within this window.
    QTest.qWait(fade_out_ms + 100)
    alphas: list[float] = []
    for t in range(0, glide.totalDuration(), 100):
        glide.setCurrentTime(t)
        alphas.append(layer._ghost_alpha)
    _finish_glide(layer)
    alphas.append(layer._ghost_alpha)

    assert alphas and min(alphas) == 1.0, (len(alphas), min(alphas))
    wait_for(
        lambda: layer._ghost_alpha == 0.0,
        fade_out_ms + 2000,
        "the ghost did not fade out after the glide",
    )


def test_reduced_motion_puts_the_ghost_on_the_target_at_once(
    qapp, backdrop, screens, reduced_motion
) -> None:
    layer = PointerLayer(screens[0], parent=backdrop)
    finished: list[QPointF] = []
    layer.glide_finished.connect(lambda: finished.append(QPointF(layer._ghost)))
    layer.glide_to(340, 180, 120)

    assert layer._ghost == QPointF(340, 180)
    assert layer._glide is None
    assert finished == [QPointF(340, 180)]
    QTest.qWait(200)
    assert layer._ghost == QPointF(340, 180)


def test_ghost_glides_to_its_target_as_the_clock_advances(qapp, backdrop, screens, motion) -> None:
    layer = PointerLayer(screens[0], parent=backdrop)
    finished: list[QPointF] = []
    layer.glide_finished.connect(lambda: finished.append(QPointF(layer._ghost)))
    layer.glide_to(340, 180, theme.GHOST_GLIDE_MS)
    glide = layer._glide
    assert glide is not None
    start = QPointF(layer._ghost)

    glide.setCurrentTime(theme.GHOST_GLIDE_MS // 2)
    middle = QPointF(layer._ghost)
    glide.setCurrentTime(theme.GHOST_GLIDE_MS)

    assert min(start.x(), 340.0) < middle.x() < max(start.x(), 340.0)
    assert min(start.y(), 180.0) < middle.y() < max(start.y(), 180.0)
    assert layer._ghost == QPointF(340, 180)
    assert finished == [QPointF(340, 180)]


def test_ghost_paint_does_not_rebuild_its_polygon(
    qapp, backdrop, screens, reduced_motion, monkeypatch
) -> None:
    """The ghost polygon is built when the ghost moves, never inside the paint event.

    Building it in ``paintEvent`` runs a batch of Python allocations in the middle of
    the native paint; the cyclic collector can fire there, and the objects it tears
    down corrupt the running paint (the segfault in ``_draw_ghost``). The polygon is
    precomputed when the ghost moves so the paint does no allocation-heavy work.
    """
    layer = PointerLayer(screens[0], parent=backdrop)
    layer.glide_to(340, 180, 120)
    builds = 0
    real_polygon = QPolygonF

    def counting_polygon(*args):
        nonlocal builds
        builds += 1
        return real_polygon(*args)

    monkeypatch.setattr("localdive.overlay.pointer.QPolygonF", counting_polygon)
    layer.repaint()

    assert builds == 0
    assert layer._ghost_poly is not None


def test_the_overlay_glide_lasts_one_theme_duration(qapp, backdrop, screens, motion) -> None:
    overlay = PointerOverlay(screens=screens, parent=backdrop)

    layer = overlay.glide_to(100, 100)

    assert layer is overlay.layers[0]
    assert layer._glide is not None
    assert layer._glide.duration() == theme.GHOST_GLIDE_MS


def test_the_overlay_glide_jumps_at_once_under_reduced_motion(
    qapp, backdrop, screens, reduced_motion
) -> None:
    overlay = PointerOverlay(screens=screens, parent=backdrop)

    layer = overlay.glide_to(100, 100)

    assert layer is not None
    assert layer._glide is None
    assert layer._ghost == QPointF(100, 100)


def test_temporary_overlay_returns_once_the_ghost_arrived(
    qapp, backdrop, screens, motion, monkeypatch
) -> None:
    monkeypatch.setattr(theme, "GHOST_GLIDE_MS", 20)
    pointer = PointerOverlay(screens=screens, parent=backdrop)
    overlay = cli._TemporaryOverlay(qapp, pointer)

    overlay.glide_to(Point(100, 100))

    assert pointer.layers[0]._ghost == QPointF(100, 100)
    assert not overlay.failed


def test_temporary_overlay_glide_jumps_at_once_under_reduced_motion(
    qapp, backdrop, screens, reduced_motion
) -> None:
    pointer = PointerOverlay(screens=screens, parent=backdrop)
    overlay = cli._TemporaryOverlay(qapp, pointer)

    overlay.glide_to(Point(100, 100))

    layer = pointer.layers[0]
    assert layer._glide is None
    assert layer._ghost == QPointF(100, 100)
    assert not overlay.failed


def test_hide_for_capture_restores_only_visible_layers(overlay: PointerOverlay) -> None:
    visible = overlay.show_point(800, 120)
    overlay.hide_for_capture(True)
    overlay.hide_for_capture(False)

    assert visible is not None and visible.isVisible()
    assert not overlay.layers[0].isVisible()


def test_shaped_layer_masks_to_the_ring_and_callout(qapp, backdrop, screens) -> None:
    theme.set_reduced_motion(True)
    try:
        layer = PointerLayer(screens[0], parent=backdrop, shaped=True)
        layer.show_point(100, 100, "Send")

        mask = layer.mask()
        # Only the drawn annuli are in the mask: the ring centre and the desktop
        # 30 px below it stay outside, so no black disc shows around the ring.
        assert mask.contains(QPoint(100 - theme.RING_RADIUS, 100))
        assert not mask.contains(QPoint(100, 100))
        assert not mask.contains(QPoint(100, 130))
        assert not mask.contains(QPoint(5, 200))
        assert mask.boundingRect().width() < layer.width()

        image = layer.grab().toImage()
        assert image.pixelColor(100 - theme.RING_RADIUS, 100).alpha() == 255
        assert image.pixelColor(100, 100).alpha() == 0

        layer.clear()
        assert layer.isHidden()
    finally:
        theme.set_reduced_motion(None)


def test_shaped_layer_masks_box_border_and_ghost_polygon(qapp, backdrop, screens) -> None:
    theme.set_reduced_motion(True)
    try:
        layer = PointerLayer(screens[0], parent=backdrop, shaped=True)
        layer.show_box((200, 60, 120, 80))
        layer.glide_to(80, 60, 0)

        mask = layer.mask()
        assert mask.contains(QPoint(260, 60))
        assert not mask.contains(QPoint(260, 100))
        assert not mask.contains(QPoint(200, 60))
        assert mask.contains(QPoint(84, 68))
        assert not mask.contains(QPoint(78, 58))
    finally:
        theme.set_reduced_motion(None)


def test_shaped_layer_leaves_the_desktop_visible_on_x11(qapp) -> None:
    # platformName() reports "xcb" before an application exists, so this check
    # has to run inside the test, once qapp has picked the real platform.
    if QGuiApplication.platformName() != "xcb":
        pytest.skip("needs a real X11 display without a compositor, e.g. Xvfb")
    from PySide6.QtGui import QColor, QPainter
    from PySide6.QtTest import QTest
    from PySide6.QtWidgets import QWidget

    class Backdrop(QWidget):
        def paintEvent(self, event) -> None:  # noqa: N802
            painter = QPainter(self)
            painter.fillRect(self.rect(), QColor(240, 240, 240))
            painter.end()

    theme.set_reduced_motion(True)
    backdrop = Backdrop()
    screen = qapp.primaryScreen()
    backdrop.setGeometry(screen.geometry())
    backdrop.show()
    layer = PointerLayer(screen, shaped=True)
    try:
        layer.show_point(200, 200, "Send")
        QTest.qWait(200)
        image = screen.grabWindow(0).toImage()
        # 30 px from the ring centre the desktop colour shows, not black.
        assert image.pixelColor(200, 230).red() > 200
        assert image.pixelColor(200, 200).red() > 200
    finally:
        layer.clear()
        backdrop.close()
        theme.set_reduced_motion(None)


def test_without_native_windows_no_number_is_used_as_an_address(qapp, monkeypatch) -> None:
    used = []
    monkeypatch.setattr(sys, "platform", "darwin")
    fake = SimpleNamespace(objc_object=lambda c_void_p: used.append(c_void_p))
    monkeypatch.setitem(sys.modules, "objc", fake)
    monkeypatch.setitem(sys.modules, "AppKit", SimpleNamespace(NSWindowSharingNone=0))
    monkeypatch.setattr(QGuiApplication, "platformName", lambda: "offscreen")

    assert exclude_from_capture(SimpleNamespace(winId=lambda: 7)) is False
    assert used == []
