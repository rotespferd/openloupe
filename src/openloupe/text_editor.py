"""Text and foreground controls for the currently selected touch button."""

from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .config import ButtonAppearance, ConfigError, normalize_color
from .rendering import foreground_color


class ButtonTextEditor(QWidget):
    text_edited = Signal(int, str)
    foreground_edited = Signal(int, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.index = 0
        self.appearance = ButtonAppearance()
        self.dialog = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.text_fields = QWidget()
        layout.addWidget(self.text_fields)
        text_layout = QVBoxLayout(self.text_fields)
        text_layout.setContentsMargins(0, 0, 0, 0)
        label = QLabel("Text:")
        self.text = QPlainTextEdit()
        self.text.setAccessibleName("Beschriftung der Touchfläche")
        self.text.setMaximumHeight(100)
        label.setBuddy(self.text)
        text_layout.addWidget(label)
        text_layout.addWidget(self.text)
        self.text.textChanged.connect(
            lambda: self.text_edited.emit(self.index, self.text.toPlainText())
        )
        self.overflow = QLabel(
            "Text wird unvollständig angezeigt: Auch die kleinste Schrift passt nicht."
        )
        self.overflow.setTextFormat(Qt.TextFormat.PlainText)
        self.overflow.setWordWrap(True)
        text_layout.addWidget(self.overflow)
        layout.addWidget(QLabel("Vordergrundfarbe:"))
        self.automatic = QCheckBox("Automatisch Schwarz/Weiß")
        self.automatic.toggled.connect(self.automatic_changed)
        layout.addWidget(self.automatic)
        self.hex = QLineEdit()
        self.hex.setMaxLength(7)
        self.hex.setMaximumWidth(110)
        self.hex.setAccessibleName("Vordergrundfarbe als HEX-Wert #RRGGBB")
        self.hex.textEdited.connect(self.hex_edited)
        self.hex.editingFinished.connect(self.finish_hex)
        layout.addWidget(self.hex)
        self.picker = QPushButton("Vordergrund wählen …")
        self.picker.clicked.connect(self.open_picker)
        layout.addWidget(self.picker)

    def show_button(self, index: int, appearance: ButtonAppearance, overflow: bool):
        selection_changed = index != self.index
        if selection_changed:
            self.reject_picker()
        self.index = index
        self.appearance = appearance
        with QSignalBlocker(self.text):
            # Preserve the cursor, selection and undo history during live typing.
            if selection_changed or self.text.toPlainText() != appearance.text:
                self.text.setPlainText(appearance.text)
        with QSignalBlocker(self.automatic):
            self.automatic.setChecked(appearance.foreground is None)
        with QSignalBlocker(self.hex):
            self.finish_hex()
        self.hex.setEnabled(appearance.foreground is not None)
        self.picker.setEnabled(appearance.foreground is not None)
        self.overflow.setVisible(overflow)

    def set_text_visible(self, visible: bool):
        """Offer or hide the fixed text; the foreground color always stays editable."""
        self.text_fields.setVisible(visible)

    def automatic_changed(self, automatic: bool):
        self.reject_picker()
        color = None if automatic else foreground_color(self.appearance).name()
        self.foreground_edited.emit(self.index, color)

    def hex_edited(self, text: str):
        try:
            color = normalize_color(text)
        except ConfigError:
            return
        self.foreground_edited.emit(self.index, color)

    def finish_hex(self):
        self.hex.setText(foreground_color(self.appearance).name().upper())

    def open_picker(self):
        self.reject_picker()
        index, original = self.index, self.appearance.foreground
        dialog = QColorDialog(foreground_color(self.appearance), self)
        dialog.setWindowTitle(f"Vordergrund für Touchfläche {index + 1}")
        dialog.setOption(QColorDialog.ColorDialogOption.ShowAlphaChannel, False)
        dialog.currentColorChanged.connect(
            lambda color: (
                self.foreground_edited.emit(index, color.name()) if self.dialog is dialog else None
            )
        )
        dialog.rejected.connect(
            lambda: self.foreground_edited.emit(index, original) if self.dialog is dialog else None
        )
        dialog.finished.connect(lambda: self.picker_closed(dialog))
        dialog.finished.connect(dialog.deleteLater)
        self.dialog = dialog
        dialog.open()

    def reject_picker(self):
        if self.dialog is not None:
            self.dialog.reject()

    def picker_closed(self, dialog: QColorDialog):
        if self.dialog is dialog:
            self.dialog = None
