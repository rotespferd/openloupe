"""Live S control silhouettes and square touch-button layout."""

from PySide6.QtCore import QRect, QSize, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QGridLayout, QPushButton, QSizePolicy, QWidget

from .rendering import SIDE, RenderedButton


class DeckGridLayout(QGridLayout):
    """Center the Live S controls in a grid with square touch-button cells."""

    def setGeometry(self, rect):
        margins = self.contentsMargins()
        available = rect.marginsRemoved(margins)
        control_width = sum(
            max(self.itemAtPosition(row, column).sizeHint().width() for row in range(3))
            for column in (0, 6)
        )
        horizontal_gaps = 6 * self.horizontalSpacing()
        vertical_gaps = 2 * self.verticalSpacing()
        side = max(
            0,
            min(
                (available.width() - control_width - horizontal_gaps) // 5,
                (available.height() - vertical_gaps) // 3,
            ),
        )
        width = control_width + 5 * side + horizontal_gaps + margins.left() + margins.right()
        height = 3 * side + vertical_gaps + margins.top() + margins.bottom()
        bounds = QRect(0, 0, width, height)
        bounds.moveCenter(rect.center())
        super().setGeometry(bounds)


class ControlPlaceholder(QWidget):
    def __init__(self, dial: bool, label: str, parent=None):
        super().__init__(parent)
        self.dial = dial
        self.setMinimumSize(56, 76)
        self.setAccessibleName(label)
        self.setToolTip(f"{label} · im Prototyp ohne Funktion")
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)

    def sizeHint(self):
        return QSize(60, 90)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        diameter = 42 if self.dial else 26
        rect = self.rect().adjusted(0, 0, -1, -1)
        x, y = rect.center().x(), rect.center().y()
        painter.setPen(QPen(self.palette().mid().color(), 2))
        painter.setBrush(self.palette().button())
        painter.drawEllipse(x - diameter // 2, y - diameter // 2, diameter, diameter)
        if self.dial:
            painter.setPen(QPen(self.palette().text().color(), 2))
            painter.drawLine(x, y - 15, x, y - 8)


class TouchButton(QPushButton):
    def __init__(self, index: int, parent=None):
        super().__init__(parent)
        self.index = index
        # Native button layout margins must not distort our square device-image geometry.
        self.setAttribute(Qt.WidgetAttribute.WA_LayoutUsesWidgetRect)
        self.setMinimumSize(76, 76)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setCheckable(True)
        self.setAccessibleName(f"Touchfläche {index + 1}")

    def set_content(self, rendered: RenderedButton):
        self.rendered = rendered
        self.image = rendered.image
        description = (
            f"Touchfläche {self.index + 1} · "
            f"Zeile {self.index // 5 + 1}, Spalte {self.index % 5 + 1}"
        )
        self.setToolTip(description)
        self.setAccessibleDescription(description)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        # Keep the device layout, but rasterize glyph edges at the screen's resolution.
        painter.save()
        painter.scale(self.width() / SIDE, self.height() / SIDE)
        self.rendered.paint_preview(painter)
        painter.restore()
        if self.isChecked() or self.hasFocus():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            color = QColor("#FFFFFF") if self.isChecked() else self.palette().highlight().color()
            painter.setPen(QPen(color, 4))
            painter.drawRect(self.rect().adjusted(2, 2, -2, -2))
