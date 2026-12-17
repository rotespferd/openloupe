"""Proportional SVG alpha masks, shared by button rendering and the icon browser."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtSvg import QSvgRenderer


def svg_renderer(svg: bytes | None) -> QSvgRenderer | None:
    if not svg:
        return None
    renderer = QSvgRenderer(svg)
    viewbox = renderer.viewBoxF()
    if not renderer.isValid() or viewbox.width() <= 0 or viewbox.height() <= 0:
        return None
    return renderer


def icon_image(svg: bytes, side: int, color: QColor) -> QImage:
    image = QImage(side, side, QImage.Format.Format_ARGB32_Premultiplied)
    image.fill(Qt.GlobalColor.transparent)
    renderer = svg_renderer(svg)
    if renderer is None:
        return image
    size = renderer.viewBoxF().size()
    size.scale(side, side, Qt.AspectRatioMode.KeepAspectRatio)
    bounds = QRectF(
        (side - size.width()) / 2, (side - size.height()) / 2, size.width(), size.height()
    )
    painter = QPainter(image)
    renderer.render(painter, bounds)
    painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceIn)
    painter.fillRect(image.rect(), color)
    painter.end()
    return image


def paint_icon(painter: QPainter, svg: bytes, bounds: QRectF, color: QColor) -> None:
    # Rasterize at the target screen resolution while preserving device-space layout.
    scale = painter.deviceTransform().mapRect(bounds)
    side = max(1, round(max(scale.width(), scale.height())))
    painter.drawImage(bounds, icon_image(svg, side, color))
