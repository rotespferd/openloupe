"""Searchable list of installed applications with explicit, cancellable selection."""

from collections.abc import Sequence

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
)

from .applications import Application
from .icons import normalize_search

ID_ROLE = Qt.ItemDataRole.UserRole


class ApplicationPickerDialog(QDialog):
    """After acceptance, selected_id names the chosen application."""

    def __init__(self, applications: Sequence[Application], current_id: str | None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Anwendung auswählen")
        self.setModal(True)
        self.resize(420, 520)
        self._applications = applications
        layout = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Anwendungen suchen")
        self.search.setAccessibleName("Anwendungen suchen")
        layout.addWidget(self.search)
        self.list = QListWidget()
        self.list.setAccessibleName("Installierte Anwendungen")
        layout.addWidget(self.list, 1)
        self.empty = QLabel("Keine passenden Anwendungen gefunden.")
        layout.addWidget(self.empty)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.confirm = buttons.button(QDialogButtonBox.StandardButton.Ok)
        self.confirm.setText("Auswählen")
        self.cancel = buttons.button(QDialogButtonBox.StandardButton.Cancel)
        self.cancel.setText("Abbrechen")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.search.textChanged.connect(lambda: self._show_matches(self.selected_id))
        self.list.itemActivated.connect(self.accept)
        self.list.currentItemChanged.connect(self._update_confirm)
        self._show_matches(current_id)

    @property
    def selected_id(self) -> str | None:
        item = self.list.currentItem()
        return None if item is None else item.data(ID_ROLE)

    def _show_matches(self, selected_id: str | None):
        """List what contains all search words, keeping the selection only if it is included."""
        words = normalize_search(self.search.text()).split()
        self.list.clear()
        for application in self._applications:
            name = normalize_search(application.name)
            if all(word in name for word in words):
                item = QListWidgetItem(application.name, self.list)
                item.setData(ID_ROLE, application.id)
                item.setToolTip(application.id)  # Tells applications of the same name apart.
                if application.id == selected_id:
                    self.list.setCurrentItem(item)
        self.empty.setVisible(self.list.count() == 0)
        self._update_confirm()

    def _update_confirm(self):
        self.confirm.setEnabled(self.list.currentItem() is not None)

    def keyPressEvent(self, event):
        # Enter in the search field must not accidentally confirm a highlighted result.
        if (
            event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            and self.focusWidget() is self.search
        ):
            event.accept()
            return
        super().keyPressEvent(event)
