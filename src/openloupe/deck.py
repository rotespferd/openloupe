"""Live S control silhouettes and square touch-button layout."""

from PySide6.QtCore import QRect, QSize
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QGridLayout, QPushButton, QSizePolicy, QWidget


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
        self.setMinimumSize(76, 76)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setCheckable(True)
        self.setAccessibleName(f"Touchfläche {index + 1}")

    def set_color(self, color: str):
        qcolor = QColor(color)
        channels = (qcolor.redF(), qcolor.greenF(), qcolor.blueF())
        linear = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in channels]
        luminance = sum(v * w for v, w in zip(linear, (0.2126, 0.7152, 0.0722), strict=True))
        text = "#000000" if luminance > 0.179 else "#FFFFFF"
        self.setText(str(self.index + 1))
        self.setToolTip(f"Zeile {self.index // 5 + 1}, Spalte {self.index % 5 + 1}: {color}")
        self.setStyleSheet(
            f"QPushButton {{ background-color: {color}; color: {text};"
            " border: 2px solid transparent; border-radius: 6px; font-size: 15px; }"
            f"QPushButton:checked {{ border: 2px solid {text}; }}"
            "QPushButton:focus { border: 2px solid palette(highlight); }"
        )
