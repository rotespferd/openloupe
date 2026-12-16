"""Native Qt widgets; only the colored touch keys and control silhouettes are painted."""

from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QRect, QSize, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices, QPainter, QPen
from PySide6.QtWidgets import (
    QColorDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .config import ButtonAppearance, ConfigError, normalize_color, save_config, validate_buttons
from .device import DeviceWorker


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


class MainWindow(QMainWindow):
    def __init__(self, config_path: Path, buttons: tuple[ButtonAppearance, ...]):
        super().__init__()
        self.config_path = config_path
        self.buttons_config = validate_buttons(buttons)
        self.selected = 0
        self.revision = 0
        self.dirty = not config_path.exists()
        self.dialog = None
        self.setWindowTitle("OpenLoupe")
        self.resize(800, 630)

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)
        title = QLabel("Loupedeck Live S")
        font = title.font()
        font.setPointSize(font.pointSize() + 6)
        font.setBold(True)
        title.setFont(font)
        layout.addWidget(title)
        self.connection = QLabel("Suche nach Loupedeck Live S …")
        self.connection.setWordWrap(True)
        self.connection.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.connection)

        deck = QGroupBox("Touchfläche anklicken, um die Farbe zu ändern")
        grid = DeckGridLayout(deck)
        grid.setContentsMargins(16, 20, 16, 16)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        grid.addWidget(ControlPlaceholder(True, "Drehregler oben links"), 0, 0)
        grid.addWidget(ControlPlaceholder(True, "Drehregler Mitte links"), 1, 0)
        grid.addWidget(ControlPlaceholder(False, "Taste links"), 2, 0)
        self.buttons = []
        for index, color in enumerate(self.colors):
            button = TouchButton(index)
            button.set_color(color)
            button.clicked.connect(lambda checked=False, i=index: self.open_picker(i))
            grid.addWidget(button, index // 5, index % 5 + 1)
            self.buttons.append(button)
        for row in range(3):
            grid.addWidget(ControlPlaceholder(False, f"Taste rechts {row + 1}"), row, 6)
            grid.setRowStretch(row, 1)
        for col in range(1, 6):
            grid.setColumnStretch(col, 1)
        layout.addWidget(deck, 1)

        editor = QHBoxLayout()
        self.selection = QLabel("Touchfläche 1")
        editor.addWidget(self.selection)
        editor.addStretch()
        editor.addWidget(QLabel("HEX:"))
        self.hex = QLineEdit(self.colors[0])
        self.hex.setMaxLength(7)
        self.hex.setMaximumWidth(110)
        self.hex.setAccessibleName("Farbe als HEX-Wert #RRGGBB")
        self.hex.textEdited.connect(self.hex_edited)
        self.hex.editingFinished.connect(self.finish_hex)
        editor.addWidget(self.hex)
        picker = QPushButton("Farbe wählen …")
        picker.clicked.connect(lambda: self.open_picker(self.selected))
        editor.addWidget(picker)
        layout.addLayout(editor)
        self.buttons[0].setChecked(True)

        self.saved = QLabel()
        self.saved.setWordWrap(True)
        layout.addWidget(self.saved)
        self.transfer = QLabel("Übertragung ausstehend · erfolgt beim Verbinden")
        layout.addWidget(self.transfer)
        footer = QHBoxLayout()
        hint = QLabel("Drehregler und runde Tasten sind in diesem Prototyp ohne Funktion.")
        hint.setWordWrap(True)
        footer.addWidget(hint, 1)
        folder = QPushButton("Config-Ordner öffnen")
        folder.setToolTip(str(config_path))
        folder.clicked.connect(self.open_config_folder)
        footer.addWidget(folder)
        layout.addLayout(footer)

        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.setInterval(150)
        self.save_timer.timeout.connect(self.persist)
        self.worker = DeviceWorker(self.colors, self)
        self.worker.status_changed.connect(self.device_status)
        self.worker.synchronized.connect(self.synchronized)
        self.worker.start()
        self.persist()

    def select_key(self, index: int):
        self.selected = index
        for i, button in enumerate(self.buttons):
            button.setChecked(i == index)
        self.selection.setText(f"Touchfläche {index + 1}")
        self.hex.setText(self.colors[index])

    def open_picker(self, index: int):
        self.select_key(index)
        if self.dialog is not None:
            self.dialog.close()
        dialog = QColorDialog(QColor(self.colors[index]), self)
        dialog.setWindowTitle(f"Farbe für Touchfläche {index + 1}")
        dialog.setOption(QColorDialog.ColorDialogOption.ShowAlphaChannel, False)
        original = self.colors[index]
        dialog.currentColorChanged.connect(lambda color: self.set_color(index, color.name()))
        # Live previews also update JSON. Cancel restores the starting color.
        dialog.rejected.connect(lambda: self.set_color(index, original))
        dialog.finished.connect(lambda: dialog.deleteLater())
        dialog.finished.connect(self.picker_closed)
        self.dialog = dialog
        dialog.open()

    def picker_closed(self, result):
        self.dialog = None

    def hex_edited(self, text: str):
        try:
            color = normalize_color(text)
        except ConfigError:
            return  # Do not send partially typed values to the device.
        self.set_color(self.selected, color, update_hex=False)

    def finish_hex(self):
        self.hex.setText(self.colors[self.selected])

    def set_color(self, index: int, color: str, update_hex: bool = True):
        self.set_button(
            index,
            replace(self.buttons_config[index], background=normalize_color(color)),
            update_hex=update_hex,
        )

    @property
    def colors(self) -> tuple[str, ...]:
        return tuple(button.background for button in self.buttons_config)

    def set_button(self, index: int, appearance: ButtonAppearance, update_hex: bool = True):
        buttons = list(self.buttons_config)
        buttons[index] = appearance
        updated = validate_buttons(buttons)
        if updated == self.buttons_config:
            return
        self.buttons_config = updated
        color = updated[index].background
        self.buttons[index].set_color(color)
        if index == self.selected and update_hex:
            self.hex.setText(color)
        self.revision += 1
        self.dirty = True
        self.saved.setText("Speichere Konfiguration …")
        self.transfer.setText("Übertragung ausstehend · erfolgt bei bestehender Verbindung sofort")
        self.worker.set_colors(self.colors, self.revision)
        self.save_timer.start()

    def persist(self) -> bool:
        try:
            if self.dirty:
                save_config(self.config_path, self.buttons_config)
            self.dirty = False
            self.saved.setText("Konfiguration lokal gespeichert")
            self.saved.setToolTip(str(self.config_path))
            return True
        except OSError as error:
            self.saved.setText(f"Speichern fehlgeschlagen: {error}")
            return False

    def synchronized(self, revision: int):
        if revision == self.revision:
            self.transfer.setText("Alle Farben vom Gerät bestätigt")

    def device_status(self, message: str):
        self.connection.setText(message)
        if not message.startswith("Verbunden"):
            self.transfer.setText("Übertragung ausstehend · erfolgt beim Verbinden")

    def open_config_folder(self):
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.config_path.parent)))

    def closeEvent(self, event):
        if self.dialog is not None:
            self.dialog.reject()
        self.save_timer.stop()
        if not self.persist():
            QMessageBox.warning(
                self,
                "Konfiguration nicht gespeichert",
                "Die Konfiguration konnte nicht gespeichert werden. "
                "Bitte den Speicherpfad und die Zugriffsrechte prüfen.",
            )
            event.ignore()
            return
        self.worker.stop()
        # Serial reads are bounded and observe the stop event. Never destroy a running QThread.
        self.worker.wait()
        event.accept()
