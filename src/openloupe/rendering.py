"""Rasterize device-sized button content once for preview and USB output."""

import sys
from array import array
from dataclasses import dataclass

from PySide6.QtCore import QPointF, QRectF
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QGuiApplication,
    QImage,
    QPainter,
    QTextLayout,
    QTextOption,
)

from .config import ButtonAppearance
from .svg import paint_icon, svg_renderer

SIDE = 90
PADDING = 6
TEXT_SIDE = SIDE - 2 * PADDING
MIN_FONT_SIZE = 10
MAX_FONT_SIZE = 26
MAX_UNBROKEN_WORD_LENGTH = 8
HIGHLIGHT_OPACITY = 0.35


@dataclass(frozen=True)
class RenderedButton:
    image: QImage
    rgb565: bytes
    text_overflow: bool
    _appearance: ButtonAppearance
    _layouts: tuple[QTextLayout, ...]
    _height: float
    icon_missing: bool = False
    _icon_svg: bytes | None = None
    _highlighted: bool = False

    def paint_preview(self, painter: QPainter) -> None:
        """Draw the measured device layout at the painter's current resolution."""
        _paint_content(
            painter,
            self._appearance,
            self._layouts,
            self._height,
            self.text_overflow,
            self._icon_svg,
            self._highlighted,
        )


def foreground_color(appearance: ButtonAppearance) -> QColor:
    if appearance.foreground is not None:
        return QColor(appearance.foreground)
    color = QColor(appearance.background)
    channels = (color.redF(), color.greenF(), color.blueF())
    linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in channels]
    luminance = sum(v * w for v, w in zip(linear, (0.2126, 0.7152, 0.0722), strict=True))
    return QColor("#000000" if luminance > 0.179 else "#FFFFFF")


def _layout_text(
    text: str, font: QFont, max_height: float = TEXT_SIDE
) -> tuple[list[QTextLayout], float, bool]:
    """Keep the measured layouts for drawing; stop after the first overflowing line."""
    option = QTextOption()
    option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
    layouts = []
    height = 0.0
    for paragraph in text.split("\n"):
        utf16 = paragraph.encode("utf-16-le")
        layout = QTextLayout(paragraph, font)
        layout.setTextOption(option)
        layouts.append(layout)
        if not paragraph:
            height += QFontMetricsF(font).height()
            if height > max_height:
                return layouts, height, True
            continue
        layout.beginLayout()
        while (line := layout.createLine()).isValid():
            line.setLineWidth(TEXT_SIDE)
            line.setPosition(QPointF((TEXT_SIDE - line.naturalTextWidth()) / 2, height))
            height += line.height()
            # Qt offsets count UTF-16 units; Python offsets count Unicode characters.
            boundary = len(utf16[: (line.textStart() + line.textLength()) * 2].decode("utf-16-le"))
            splits_short_word = _splits_short_word(paragraph, boundary)
            if height > max_height or line.naturalTextWidth() > TEXT_SIDE or splits_short_word:
                layout.endLayout()
                return layouts, height, True
        layout.endLayout()
    return layouts, height, False


def _splits_short_word(text: str, boundary: int) -> bool:
    if boundary == len(text) or not boundary:
        return False
    if text[boundary - 1].isspace() or text[boundary].isspace():
        return False
    # Only inspect enough surrounding characters to distinguish short from long words.
    left = text[max(0, boundary - MAX_UNBROKEN_WORD_LENGTH) : boundary].split()[-1]
    right = text[boundary : boundary + MAX_UNBROKEN_WORD_LENGTH].split()[0]
    return len(left) + len(right) <= MAX_UNBROKEN_WORD_LENGTH


def _rgb565(image: QImage) -> bytes:
    """Return little-endian RGB565 pixels, as the device expects them."""
    converted = image.convertToFormat(QImage.Format.Format_RGB16)
    row_length = 2 * image.width()
    data, stride = converted.constBits(), converted.bytesPerLine()  # Rows may be padded.
    pixels = array("H")  # Qt stores each pixel in the byte order of the machine.
    for y in range(image.height()):
        pixels.frombytes(data[y * stride : y * stride + row_length])
    if sys.byteorder == "big":
        pixels.byteswap()
    return pixels.tobytes()


def render_button(
    appearance: ButtonAppearance, icon_svg: bytes | None = None, highlighted: bool = False
) -> RenderedButton:
    has_icon = appearance.icon is not None and svg_renderer(icon_svg) is not None
    icon_svg = icon_svg if has_icon else None
    image = QImage(SIDE, SIDE, QImage.Format.Format_RGB32)
    image.setDevicePixelRatio(1)
    overflow = False
    layouts = []
    height = 0.0
    if appearance.text.strip():
        font = QFont(QGuiApplication.font())
        font.setWeight(QFont.Weight.DemiBold)
        for size in range(MAX_FONT_SIZE, MIN_FONT_SIZE - 1, -1):
            font.setPixelSize(size)
            if has_icon:
                layouts, height, overflow = _layout_text(appearance.text, font, 34)
            else:
                layouts, height, overflow = _layout_text(appearance.text, font)
            if not overflow:
                break
    painter = QPainter(image)
    _paint_content(painter, appearance, tuple(layouts), height, overflow, icon_svg, highlighted)
    painter.end()
    return RenderedButton(
        image,
        _rgb565(image),
        overflow,
        appearance,
        tuple(layouts),
        height,
        appearance.icon is not None and not has_icon,
        icon_svg,
        highlighted,
    )


def _paint_content(
    painter: QPainter,
    appearance: ButtonAppearance,
    layouts: tuple[QTextLayout, ...],
    height: float,
    overflow: bool,
    icon_svg: bytes | None,
    highlighted: bool,
) -> None:
    painter.save()
    painter.fillRect(QRectF(0, 0, SIDE, SIDE), QColor(appearance.background))
    painter.setPen(foreground_color(appearance))
    painter.setClipRect(QRectF(PADDING, PADDING, TEXT_SIDE, TEXT_SIDE))
    # Overflow starts at the top so even an excessively long text has visible content.
    text_top = PADDING if overflow else PADDING + (TEXT_SIDE - height) / 2
    text_height = TEXT_SIDE
    if icon_svg is not None:
        icon_side, icon_top = TEXT_SIDE, PADDING
        if layouts:
            icon_side = 40
            text_height = min(height, 34)
            group_top = (SIDE - icon_side - 4 - text_height) / 2
            if appearance.text_position == "above":
                text_top, icon_top = group_top, group_top + text_height + 4
            else:
                icon_top, text_top = group_top, group_top + icon_side + 4
        paint_icon(
            painter,
            icon_svg,
            QRectF((SIDE - icon_side) / 2, icon_top, icon_side, icon_side),
            foreground_color(appearance),
        )
    painter.setClipRect(QRectF(PADDING, text_top, TEXT_SIDE, text_height))
    origin = QPointF(PADDING, text_top)
    for layout in layouts:
        layout.draw(painter, origin)
    painter.restore()
    if highlighted:
        # The foreground color contrasts with the background on light and dark buttons.
        color = foreground_color(appearance)
        color.setAlphaF(HIGHLIGHT_OPACITY)
        painter.fillRect(QRectF(0, 0, SIDE, SIDE), color)
