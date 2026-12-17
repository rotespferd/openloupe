"""Icon assignment and text-position controls for one selected touch button."""

from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtGui import QColor, QPalette, QPixmap
from PySide6.QtWidgets import QComboBox, QLabel, QPushButton, QVBoxLayout, QWidget

from .config import ButtonAppearance
from .icon_picker import IconPickerDialog
from .icons import IconCatalog
from .rendering import RenderedButton, foreground_color
from .svg import icon_image


class ButtonIconEditor(QWidget):
    icon_edited = Signal(int, object)
    position_edited = Signal(int, str)

    def __init__(self, catalog: IconCatalog, parent=None):
        super().__init__(parent)
        self.catalog = catalog
        self.index = 0
        self.icon_id = None
        self.dialog = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.name = QLabel("Kein Icon")
        self.name.setTextFormat(Qt.TextFormat.PlainText)
        self.name.setWordWrap(True)
        layout.addWidget(self.name)
        self.preview = QLabel()
        self.preview.setFixedSize(48, 48)
        self.preview.setAutoFillBackground(True)
        layout.addWidget(self.preview)
        self.missing = QLabel("Icon nicht verfügbar. Bitte ein anderes Icon auswählen.")
        self.missing.setWordWrap(True)
        layout.addWidget(self.missing)
        self.choose = QPushButton("Icon auswählen …")
        self.choose.clicked.connect(self.open_picker)
        layout.addWidget(self.choose)
        self.remove = QPushButton("Icon entfernen")
        self.remove.clicked.connect(lambda: self.icon_edited.emit(self.index, None))
        layout.addWidget(self.remove)
        layout.addWidget(QLabel("Textposition:"))
        self.position = QComboBox()
        self.position.addItem("Unter dem Icon", "below")
        self.position.addItem("Über dem Icon", "above")
        self.position.setAccessibleName("Textposition zum Icon")
        self.position.currentIndexChanged.connect(
            lambda: self.position_edited.emit(self.index, self.position.currentData())
        )
        layout.addWidget(self.position)

    def show_button(self, index: int, appearance: ButtonAppearance, rendered: RenderedButton):
        if index != self.index:
            self.reject_picker()
        self.index = index
        self.icon_id = appearance.icon
        entry = self.catalog.resolve(self.icon_id)
        self.name.setText(entry.name if entry else (self.icon_id or "Kein Icon"))
        self.choose.setText("Icon ersetzen …" if self.icon_id else "Icon auswählen …")
        self.remove.setEnabled(self.icon_id is not None)
        self.missing.setVisible(rendered.icon_missing)
        self.preview.clear()
        self.preview.setVisible(entry is not None and not rendered.icon_missing)
        if entry and not rendered.icon_missing:
            palette = self.preview.palette()
            palette.setColor(QPalette.ColorRole.Window, QColor(appearance.background))
            self.preview.setPalette(palette)
            self.preview.setPixmap(
                QPixmap.fromImage(
                    icon_image(self.catalog.svg(self.icon_id), 48, foreground_color(appearance))
                )
            )
        with QSignalBlocker(self.position):
            self.position.setCurrentIndex(self.position.findData(appearance.text_position))

    def open_picker(self):
        self.reject_picker()
        index = self.index
        dialog = IconPickerDialog(self.catalog, self.icon_id, self)
        dialog.icon_selected.connect(
            lambda icon_id: self.icon_edited.emit(index, icon_id) if self.dialog is dialog else None
        )
        dialog.finished.connect(lambda: self.picker_closed(dialog))
        dialog.finished.connect(dialog.deleteLater)
        self.dialog = dialog
        dialog.open()

    def picker_closed(self, dialog):
        if self.dialog is dialog:
            self.dialog = None

    def reject_picker(self):
        if self.dialog is not None:
            self.dialog.reject()
