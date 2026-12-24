"""Pointer layers: one transparent, click-through window per screen that points at things."""

from __future__ import annotations

from collections.abc import Sequence

from PySide6.QtCore import (
    QEasingCurve,
    QPoint,
    QPointF,
    QRect,
    QRectF,
    Qt,
    QTimer,
    QVariantAnimation,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QCursor,
    QGuiApplication,
    QImage,
    QPainter,
    QPen,
    QPolygonF,
    QRegion,
    QScreen,
)
from PySide6.QtWidgets import QWidget

from localdive.overlay import strings, theme
from localdive.overlay.compositor import x11_compositor_running
from localdive.overlay.theme import (
    GHOST_FADE_MS,
    GHOST_LINGER_MS,
    LABEL_RADIUS,
    RING_RADIUS,
    Palette,
    font,
    motion_duration,
    rgba,
)

WDA_EXCLUDEFROMCAPTURE = 0x11
WDA_MONITOR = 0x01


class PointerLayer(QWidget):
    """Draws a pulsing ring, a highlight box, a label callout and a ghost cursor on one screen.

    Coordinates passed in are global screen coordinates. ``to_local`` maps them onto this
    window, which covers exactly one screen.
    """

    glide_finished = Signal()

    def __init__(
        self,
        screen: QScreen,
        palette: Palette | None = None,
        *,
        parent: QWidget | None = None,
        shaped: bool | None = None,
    ) -> None:
        super().__init__(parent)
        # Without an X11 compositor a full-screen translucent layer paints opaque
        # black, so fall back to a shaped window masked to the drawn marks.
        self._shaped = (
            shaped
            if shaped is not None
            else parent is None
            and QGuiApplication.platformName() == "xcb"
            and x11_compositor_running() is False
        )
        self._p = palette if palette is not None else Palette()
        geometry = screen.geometry()
        try:
            self._dpr = max(1.0, float(screen.devicePixelRatio()))
        except (AttributeError, TypeError):
            self._dpr = 1.0
        # macOS places points in the unit Qt uses. Windows and X11 use physical pixels.
        self._scale = 1.0 if QGuiApplication.platformName() == "cocoa" else self._dpr
        self._global_geometry = QRect(
            geometry.x(),
            geometry.y(),
            round(geometry.width() * self._scale),
            round(geometry.height() * self._scale),
        )
        self._origin = self._global_geometry.topLeft()
        self._screen_name = screen.name()
        if parent is None:
            flags = (
                Qt.WindowType.Tool
                | Qt.WindowType.FramelessWindowHint
                | Qt.WindowType.WindowStaysOnTopHint
                | Qt.WindowType.WindowTransparentForInput
            )
            if QGuiApplication.platformName() == "xcb":
                # openbox and xfwm4 would wrap the layer in a frame that takes every click.
                flags |= Qt.WindowType.BypassWindowManagerHint
            self.setWindowFlags(flags)
            if self._shaped:
                self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
            else:
                self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            self.setAttribute(Qt.WidgetAttribute.WA_MacAlwaysShowToolWindow)
            self.setWindowTitle(strings.PRODUCT_NAME)
            self.setGeometry(geometry)
        else:
            # Embedded (screenshots, tests): transparent over the parent, clicks pass through.
            self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
            self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            self.setGeometry(QRect(geometry.topLeft(), geometry.size()))
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setFont(font(theme.FONT_SMALL_PX, theme.FONT_WEIGHT))
        self._ring: QPoint | None = None
        self._label = ""
        self._box: QRect | None = None
        self._ghost: QPointF | None = None
        self._ghost_poly: QPolygonF | None = None
        self._ghost_alpha = 0.0
        self._pulse_phase = 0.0
        self._pulse: QVariantAnimation | None = None
        self._glide: QVariantAnimation | None = None
        self._fade: QVariantAnimation | None = None
        self._linger = QTimer(self)
        self._linger.setSingleShot(True)
        self._linger.timeout.connect(self._fade_ghost)
        self._excluded = False
        self.visible_before_hide = False
        self._mask_cache: dict[tuple, QRegion] = {}
        self._update_mask()

    @property
    def screen_name(self) -> str:
        return self._screen_name

    @property
    def origin(self) -> QPoint:
        return QPoint(self._origin)

    @property
    def device_pixel_ratio(self) -> float:
        return self._dpr

    @property
    def global_geometry(self) -> QRect:
        """The screen in the unit of the points passed in."""
        return QRect(self._global_geometry)

    def to_local(self, x: int, y: int) -> QPoint:
        return QPoint(
            round((int(x) - self._origin.x()) / self._scale),
            round((int(y) - self._origin.y()) / self._scale),
        )

    def to_local_rect(self, box: tuple[int, int, int, int]) -> QRect:
        x1, y1, x2, y2 = box
        return QRect(self.to_local(x1, y1), self.to_local(x2, y2)).normalized()

    def contains(self, x: int, y: int) -> bool:
        return self._global_geometry.contains(x, y)

    # ---------------------------------------------------------------- drawing commands

    def show_point(self, x: int, y: int, label: str = "") -> None:
        self._ring = self.to_local(x, y)
        self._label = label
        self._update_mask()
        self._start_pulse()
        self._appear()

    def show_box(self, box: tuple[int, int, int, int], label: str = "") -> None:
        x, y, width, height = box
        self._box = self.to_local_rect((x, y, x + width, y + height))
        if label:
            self._label = label
        self._update_mask()
        self._appear()

    def glide_to(self, x: int, y: int, duration_ms: int) -> None:
        """Move the ghost cursor to a point over ``duration_ms``."""
        target = QPointF(self.to_local(x, y))
        start = self._ghost if self._ghost is not None else self._cursor_start()
        self._stop_anim("_glide")
        self._stop_anim("_fade")
        self._linger.stop()
        self._ghost_alpha = 1.0
        if duration_ms <= 0 or motion_duration() == 0:
            self._move_ghost(target)
            self._update_mask()
            self.update()
            self._linger_then_fade()
            self.glide_finished.emit()
            return
        self._move_ghost(start)
        self._update_mask()
        anim = QVariantAnimation(self)
        anim.setDuration(duration_ms)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.valueChanged.connect(lambda value: self._on_glide(start, target, float(value)))
        anim.finished.connect(self.glide_finished)
        anim.finished.connect(self._linger_then_fade)
        self._glide = anim
        self._appear()
        anim.start()

    def clear(self) -> None:
        self._ring = None
        self._label = ""
        self._box = None
        self._move_ghost(None)
        self._ghost_alpha = 0.0
        for name in ("_glide", "_fade"):
            self._stop_anim(name)
        self._stop_pulse()
        self._linger.stop()
        self._update_mask()
        self.hide()
        self.update()

    def showEvent(self, event) -> None:  # noqa: N802
        super().showEvent(event)
        if self.isWindow() and not self._excluded:
            # The native window only exists once shown, so this runs on first show.
            self._excluded = exclude_from_capture(self)

    # ---------------------------------------------------------------- internals

    def _appear(self) -> None:
        self.show()
        if self.windowFlags() & Qt.WindowType.BypassWindowManagerHint:
            self.raise_()
        self.update()

    def _cursor_start(self) -> QPointF:
        local = QPointF(self.mapFromGlobal(QCursor.pos()))
        return QPointF(
            min(max(local.x(), 0.0), float(self.width())),
            min(max(local.y(), 0.0), float(self.height())),
        )

    def _on_glide(self, start: QPointF, target: QPointF, progress: float) -> None:
        self._move_ghost(start + (target - start) * progress)
        self._update_mask()
        self.update()

    def _move_ghost(self, pos: QPointF | None) -> None:
        """Move the ghost and rebuild its polygon outside the paint event.

        Building the polygon allocates several Python objects; doing it inside
        ``paintEvent`` lets those allocations trigger a cyclic collection in the
        middle of the native paint, so it happens here instead.
        """
        self._ghost = pos
        self._ghost_poly = (
            QPolygonF([pos + offset for offset in _GHOST_ARROW]) if pos is not None else None
        )

    def _linger_then_fade(self) -> None:
        self._linger.start(GHOST_LINGER_MS)

    def _fade_ghost(self) -> None:
        self._stop_anim("_fade")
        anim = QVariantAnimation(self)
        anim.setStartValue(1.0)
        anim.setEndValue(0.0)
        anim.setDuration(GHOST_FADE_MS if motion_duration() else 0)
        anim.valueChanged.connect(lambda value: self._set_ghost_alpha(float(value)))
        anim.finished.connect(lambda: self._set_ghost_alpha(0.0))
        self._fade = anim
        anim.start()

    def _set_ghost_alpha(self, alpha: float) -> None:
        self._ghost_alpha = alpha
        if alpha <= 0.0:
            self._update_mask()
        self.update()

    def _start_pulse(self) -> None:
        self._stop_pulse()
        if motion_duration() == 0:
            self._pulse_phase = 0.0
            return
        anim = QVariantAnimation(self)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setDuration(theme.PULSE_MS)
        anim.setLoopCount(-1)
        anim.setEasingCurve(QEasingCurve.Type.InOutSine)
        anim.valueChanged.connect(self._on_pulse)
        self._pulse = anim
        anim.start()

    def _stop_pulse(self) -> None:
        if self._pulse is not None:
            self._pulse.stop()
            self._pulse.deleteLater()
            self._pulse = None
        self._pulse_phase = 0.0

    def _ring_geometry(self) -> tuple[float, float]:
        """Ring and halo radii for the current pulse phase.

        Shaped windows quantize both to whole pixels so the mask only has to
        change when the drawn ring actually moves to a new pixel ring.
        """
        radius = RING_RADIUS + 4.0 * self._pulse_phase
        halo = RING_RADIUS + 8.0 + 8.0 * self._pulse_phase
        if self._shaped:
            return float(round(radius)), float(round(halo))
        return radius, halo

    def _on_pulse(self, value: float) -> None:
        before = self._ring_geometry()
        self._pulse_phase = float(value)
        if self._shaped and self._ring_geometry() != before:
            self._update_mask()
        self.update()

    def _stop_anim(self, name: str) -> None:
        anim = getattr(self, name)
        if anim is not None:
            anim.stop()
            anim.deleteLater()
            setattr(self, name, None)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        # A shaped window has no alpha to blend with: anything translucent or
        # antialiased against the unpainted backing store comes out black or
        # stacks up frame after frame, so shaped marks are opaque and hard-edged
        # and the mask covers exactly the pixels drawn here.
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, not self._shaped)
        painter.setLayoutDirection(self.layoutDirection())
        if self._box is not None and not self._box.isEmpty():
            self._draw_box(painter)
        if self._ring is not None:
            self._draw_ring(painter)
            if self._label:
                self._draw_callout(painter, self._ring)
        if self._ghost is not None and self._ghost_alpha > 0.0:
            self._draw_ghost(painter)

    def _draw_box(self, painter: QPainter) -> None:
        ring_color = self._p.ring
        # Border only when shaped; the translucent fill has no alpha to blend with.
        painter.setBrush(Qt.BrushStyle.NoBrush if self._shaped else rgba(ring_color, 36))
        painter.setPen(QPen(ring_color, 2.0))
        painter.drawRoundedRect(QRectF(self._box), 8.0, 8.0)

    def _draw_ring(self, painter: QPainter) -> None:
        ring_color = self._p.ring
        radius, halo = self._ring_geometry()
        painter.setBrush(Qt.BrushStyle.NoBrush if self._shaped else rgba(ring_color, 44))
        painter.setPen(QPen(ring_color, 2.5))
        painter.drawEllipse(QPointF(self._ring), radius, radius)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        halo_color = (
            ring_color if self._shaped else rgba(ring_color, int(110 * (1.0 - self._pulse_phase)))
        )
        painter.setPen(QPen(halo_color, 2.0 if self._shaped else 1.0))
        painter.drawEllipse(QPointF(self._ring), halo, halo)

    def _draw_ghost(self, painter: QPainter) -> None:
        painter.setOpacity(1.0 if self._shaped else self._ghost_alpha)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, not self._shaped)
        painter.setPen(QPen(QColor(20, 20, 24), 1.5))
        painter.setBrush(QColor(255, 255, 255))
        painter.drawPolygon(self._ghost_poly)
        painter.setOpacity(1.0)

    def _update_mask(self) -> None:
        """Shaped-window fallback: clip the window to the pixels being drawn.

        Every unpainted pixel inside the mask shows as black (there is no
        alpha to blend with and nothing clears the backing store between
        frames), so the mask is built from the marks as actually rasterized
        -- ring and halo, box border, callout, ghost polygon -- never from
        their bounding shapes, which a geometric approximation cannot match
        pixel for pixel.
        """
        if not self._shaped:
            return
        region = QRegion()
        if self._box is not None and not self._box.isEmpty():
            box = self._box
            region += self._mask_region(
                ("box", box.x(), box.y(), box.width(), box.height()),
                box.adjusted(-2, -2, 2, 2),
                self._draw_box,
            )
        if self._ring is not None:
            radius, halo = self._ring_geometry()
            extent = int(halo) + 2
            region += self._mask_region(
                ("ring", self._ring.x(), self._ring.y(), radius, halo),
                QRect(
                    self._ring.x() - extent,
                    self._ring.y() - extent,
                    extent * 2,
                    extent * 2,
                ),
                self._draw_ring,
            )
            if self._label:
                callout_box = self._callout_geometry(self._ring, self._label)[0]
                bounds = callout_box.toAlignedRect().adjusted(-1, -1, 1, 1)
                region += self._mask_region(
                    (
                        "callout",
                        bounds.x(),
                        bounds.y(),
                        bounds.width(),
                        bounds.height(),
                        self._label,
                        self.layoutDirection(),
                    ),
                    bounds,
                    lambda painter: self._draw_callout(painter, self._ring),
                )
        if self._ghost is not None and self._ghost_alpha > 0.0:
            bounds = QRect(round(self._ghost.x()) - 2, round(self._ghost.y()) - 2, 18, 24)
            region += self._mask_region(
                ("ghost", bounds.x(), bounds.y()),
                bounds,
                self._draw_ghost,
                cache=False,
            )
        if region.isEmpty():
            # X11 reads an empty mask as no mask, which would show the whole black window.
            self.hide()
            return
        self.setMask(region)

    def _mask_region(self, key, bounds: QRect, draw, *, cache: bool = True) -> QRegion:
        """Region of the pixels ``draw`` paints inside ``bounds``.

        The mark is rendered offscreen exactly as ``paintEvent`` draws it and
        the opaque pixels become the mask, so no unpainted pixel is included.
        """
        if cache and key in self._mask_cache:
            return self._mask_cache[key]
        image = QImage(bounds.size(), QImage.Format.Format_ARGB32_Premultiplied)
        image.fill(Qt.GlobalColor.transparent)
        painter = QPainter(image)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        painter.setLayoutDirection(self.layoutDirection())
        painter.translate(-bounds.topLeft())
        draw(painter)
        painter.end()
        region = QRegion()
        for y in range(image.height()):
            run_start = None
            for x in range(image.width() + 1):
                opaque = x < image.width() and image.pixelColor(x, y).alpha() > 0
                if opaque and run_start is None:
                    run_start = x
                elif not opaque and run_start is not None:
                    region += QRect(bounds.x() + run_start, bounds.y() + y, x - run_start, 1)
                    run_start = None
        if cache:
            if len(self._mask_cache) > 64:
                self._mask_cache.clear()
            self._mask_cache[key] = region
        return region

    def _draw_callout(self, painter: QPainter, anchor: QPoint) -> None:
        box, label = self._callout_geometry(anchor, self._label)
        painter.setPen(Qt.PenStyle.NoPen)
        background = QColor(self._p.callout_bg)
        if self._shaped:
            background.setAlpha(255)
        painter.setBrush(background)
        painter.drawRoundedRect(box, LABEL_RADIUS, LABEL_RADIUS)
        painter.setPen(self._p.text)
        painter.drawText(box, Qt.AlignmentFlag.AlignCenter, label)

    def _callout_geometry(self, anchor: QPoint, label: str) -> tuple[QRectF, str]:
        metrics = self.fontMetrics()
        margin = 8
        available = max(self.width() - 2 * margin, 1)
        text_rect = metrics.boundingRect(label)
        if text_rect.width() + 20 > available:
            # The label does not fit even with the margins; elide it to the measured space.
            elide = (
                Qt.TextElideMode.ElideLeft
                if self.layoutDirection() is Qt.LayoutDirection.RightToLeft
                else Qt.TextElideMode.ElideRight
            )
            label = metrics.elidedText(label, elide, available - 20)
            text_rect = metrics.boundingRect(label)
        width = text_rect.width() + 20
        height = text_rect.height() + 12
        right = anchor.x() + RING_RADIUS + 10
        left = anchor.x() - RING_RADIUS - 10 - width
        candidates = (
            (left, right)
            if self.layoutDirection() is Qt.LayoutDirection.RightToLeft
            else (right, left)
        )
        x = next(
            (
                candidate
                for candidate in candidates
                if margin <= candidate and candidate + width <= self.width() - margin
            ),
            min(max(candidates[0], margin), self.width() - margin - width),
        )
        y = anchor.y() - height - 8
        if y < 8:
            y = anchor.y() + RING_RADIUS + 8
        return QRectF(x, y, width, height), label


_GHOST_ARROW = [
    QPointF(0, 0),
    QPointF(0, 16),
    QPointF(4.6, 12.6),
    QPointF(7.6, 19),
    QPointF(10.2, 17.8),
    QPointF(7.3, 11.6),
    QPointF(12.4, 11.6),
]


# ---------------------------------------------------------------- capture exclusion


def exclude_from_capture(widget: QWidget) -> bool:
    """Keep a window out of screen captures where the platform supports that.

    Windows: SetWindowDisplayAffinity. macOS: NSWindow sharingType through pyobjc. Linux has
    no such API; the overlay hides for the capture frame instead.
    """
    # winId() is a real window only here. The offscreen platform of the tests counts 1, 2, 3, and
    # macOS ends the process when such a number is used as an address.
    native = QGuiApplication.platformName()
    if native == "windows":
        return _exclude_windows(widget)
    if native == "cocoa":
        return _exclude_macos(widget)
    return False


def _exclude_windows(widget: QWidget) -> bool:
    try:
        import ctypes

        set_affinity = ctypes.windll.user32.SetWindowDisplayAffinity
        set_affinity.restype = ctypes.c_int
        hwnd = ctypes.c_void_p(int(widget.winId()))
        for flag in (WDA_EXCLUDEFROMCAPTURE, WDA_MONITOR):
            if set_affinity(hwnd, flag):
                return True
    except Exception:
        return False
    return False


def _exclude_macos(widget: QWidget) -> bool:
    try:
        import objc
        from AppKit import NSWindowSharingNone

        view = objc.objc_object(c_void_p=int(widget.winId()))
        view.window().setSharingType_(NSWindowSharingNone)
        return True
    except Exception:
        return False


# ---------------------------------------------------------------- multi-screen routing


def screen_index(geometries: Sequence[QRect], x: int, y: int) -> int | None:
    """Index of the screen whose geometry contains a global point, or None."""
    for index, geometry in enumerate(geometries):
        if geometry.contains(x, y):
            return index
    return None


class PointerOverlay:
    """Routes global points to the layer of the screen they fall on."""

    def __init__(
        self,
        *,
        palette: Palette | None = None,
        screens: Sequence[QScreen] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        self._palette = palette
        self._parent = parent
        self._layout_direction = Qt.LayoutDirection.LeftToRight
        self._layers: list[PointerLayer] = []
        self._hidden = False
        for screen in screens or ():
            self._layers.append(self._make_layer(screen))

    @property
    def layers(self) -> list[PointerLayer]:
        return list(self._layers)

    def sync_screens(self) -> None:
        """Create a layer for every screen that lacks one and drop layers without a screen."""
        wanted = list(QGuiApplication.screens())
        names = {screen.name() for screen in wanted}
        present = {layer.screen_name for layer in self._layers}
        for screen in wanted:
            if screen.name() not in present:
                self._layers.append(self._make_layer(screen))
        keep = []
        for layer in self._layers:
            if layer.screen_name in names:
                keep.append(layer)
            else:
                layer.clear()
                layer.deleteLater()
        self._layers = keep

    def _make_layer(self, screen: QScreen) -> PointerLayer:
        layer = PointerLayer(screen, self._palette, parent=self._parent)
        layer.setLayoutDirection(self._layout_direction)
        return layer

    def set_layout_direction(self, direction: Qt.LayoutDirection) -> None:
        self._layout_direction = direction
        for layer in self._layers:
            layer.setLayoutDirection(direction)

    def layer_for(self, x: int, y: int) -> PointerLayer | None:
        for layer in self._layers:
            if layer.contains(x, y):
                return layer
        return None

    def show_point(self, x: int, y: int, label: str = "") -> PointerLayer | None:
        layer = self.layer_for(x, y)
        if layer is not None:
            for other in self._layers:
                if other is not layer:
                    other.clear()
            layer.show_point(x, y, label)
        return layer

    def show_box(self, box: tuple[int, int, int, int], label: str = "") -> PointerLayer | None:
        x, y, width, height = box
        layer = self.layer_for(x + width // 2, y + height // 2)
        if layer is not None:
            layer.show_box(box, label)
        return layer

    def glide_to(self, x: int, y: int) -> PointerLayer | None:
        """Glide the ghost cursor to a point over the theme's glide duration."""
        layer = self.layer_for(x, y)
        if layer is None:
            return None
        layer.glide_to(x, y, theme.GHOST_GLIDE_MS)
        return layer

    def clear(self) -> None:
        for layer in self._layers:
            layer.clear()

    def hide(self) -> None:
        """Hide the pointer and discard its marks."""
        self.clear()

    def hide_for_capture(self, hidden: bool) -> None:
        """Linux fallback: hide the layers while a screenshot is taken, then restore them."""
        if hidden == self._hidden:
            return
        self._hidden = hidden
        for layer in self._layers:
            if hidden:
                layer.visible_before_hide = layer.isVisible()
                layer.hide()
            else:
                layer.setVisible(layer.visible_before_hide)

    @property
    def hidden_for_capture(self) -> bool:
        return self._hidden
