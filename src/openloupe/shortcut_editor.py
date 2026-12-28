"""Fields to compose a shortcut without pressing it and to choose how it is triggered."""

from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QCompleter,
    QGridLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .keyboard import Access
from .keys import KEYS, MODIFIERS, in_table_order, key_label, shortcut_label

NO_KEY_LABEL = "Keine"
LAYOUT_HINT = "Die Tasten sind wie auf einer US-Tastatur bezeichnet."


class _Selector(QComboBox):
    def wheelEvent(self, event):
        # Scrolling the sidebar must not change the shortcut.
        event.ignore()


class _KeySelector(_Selector):
    """A list of all keys except modifiers that can be searched by typing."""

    def __init__(self):
        super().__init__()
        self.setEditable(True)
        self.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        completer = self.completer()
        completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.addItem(NO_KEY_LABEL, None)
        group = None
        for key in KEYS.values():
            if key.name in MODIFIERS:
                continue
            if key.group != group:
                self.insertSeparator(self.count())
                group = key.group
            self.addItem(key.label, key.name)
        self.lineEdit().editingFinished.connect(self.accept_text)

    def show_key(self, name: str | None) -> None:
        with QSignalBlocker(self):
            self.setCurrentIndex(0 if name is None else self.findData(name))

    def accept_text(self) -> None:
        """Select the key that was typed, or show the selected one again if there is none."""
        # Separators have an empty text, which must not be found.
        text = self.currentText().strip() or NO_KEY_LABEL
        index = self.findText(text, Qt.MatchFlag.MatchFixedString)
        if index < 0:
            index = self.currentIndex()
        self.setCurrentIndex(index)
        self.setEditText(self.itemText(index))


class ShortcutFields(QWidget):
    """Show and edit the keys and the mode of a shortcut and the access needed to trigger it."""

    edited = Signal()
    access_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel("Tastenkürzel:"))
        self.shortcut = _wrapped_label()
        layout.addWidget(self.shortcut)

        modifiers = QGridLayout()
        self.modifiers: dict[str, QCheckBox] = {}
        for position, name in enumerate(MODIFIERS):
            # Naming the modifier once per row keeps both sides within the narrow sidebar.
            modifier, side = key_label(name).rsplit(" ", 1)
            row, column = divmod(position, 2)
            if column == 0:
                modifiers.addWidget(QLabel(modifier), row, 0)
            checkbox = QCheckBox(side)
            checkbox.setAccessibleName(key_label(name))
            checkbox.toggled.connect(self.edited)
            self.modifiers[name] = checkbox
            modifiers.addWidget(checkbox, row, column + 1)
        layout.addLayout(modifiers)

        layout.addWidget(QLabel("Taste (zum Suchen tippen):"))
        self.key = _KeySelector()
        self.key.setAccessibleName("Taste des Tastenkürzels")
        self.key.currentIndexChanged.connect(self.edited)
        layout.addWidget(self.key)
        hint = _wrapped_label()
        hint.setText(LAYOUT_HINT)
        layout.addWidget(hint)

        layout.addWidget(QLabel("Auslöseart:"))
        self.mode_selector = _Selector()
        self.mode_selector.addItem("Einmal", "once")
        self.mode_selector.addItem("Halten, solange berührt", "hold")
        self.mode_selector.setAccessibleName("Auslöseart des Tastenkürzels")
        self.mode_selector.currentIndexChanged.connect(self.edited)
        layout.addWidget(self.mode_selector)

        self.access = _wrapped_label()
        layout.addWidget(self.access)
        self.request_access = QPushButton("Freigabe anfragen")
        self.request_access.clicked.connect(self.access_requested)
        layout.addWidget(self.request_access)

    def show_shortcut(self, keys: tuple[str, ...], mode: str) -> None:
        self.shortcut.setText(shortcut_label(keys) or "Keines festgelegt")
        for name, checkbox in self.modifiers.items():
            with QSignalBlocker(checkbox):
                checkbox.setChecked(name in keys)
        self.key.show_key(next((name for name in keys if name not in MODIFIERS), None))
        with QSignalBlocker(self.mode_selector):
            self.mode_selector.setCurrentIndex(self.mode_selector.findData(mode))

    def show_access(self, access: Access, message: str) -> None:
        self.access.setText(message)
        self.request_access.setVisible(access is Access.MISSING)

    def accept_input(self) -> None:
        """Take over a key that is typed but not yet confirmed."""
        self.key.accept_text()

    def keys(self) -> tuple[str, ...]:
        names = [name for name, checkbox in self.modifiers.items() if checkbox.isChecked()]
        if (key := self.key.currentData()) is not None:
            names.append(key)
        return in_table_order(names)

    def mode(self) -> str:
        return self.mode_selector.currentData()


def _wrapped_label() -> QLabel:
    label = QLabel()
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    return label
