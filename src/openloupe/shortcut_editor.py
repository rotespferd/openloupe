"""Fields to record or compose a shortcut and to choose how it is triggered."""

from collections.abc import Mapping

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
from .keys import KEYS, LAYOUT_KEYS, MODIFIERS, Key, in_table_order, key_label, shortcut_label
from .shortcut_recorder import ShortcutRecorder

NO_KEY_LABEL = "Keine"
LAYOUT_HINT = "Die Tasten sind wie auf einer US-Tastatur bezeichnet."
RECORDING_HINT = (
    "Fängt das System ein Kürzel ab, lässt es sich unten zusammenstellen, ohne es zu drücken."
)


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
        self.show_layout({})
        self.lineEdit().editingFinished.connect(self.accept_text)

    def show_layout(self, layout: Mapping[str, str]) -> None:
        """List all keys with the labels of the layout."""
        selected = self.currentData()
        with QSignalBlocker(self):
            self.clear()
            self.addItem(NO_KEY_LABEL, None)
            group = None
            for key in _listed_keys(layout):
                if key.group != group:
                    self.insertSeparator(self.count())
                    group = key.group
                self.addItem(key_label(key.name, layout), key.name)
        self.show_key(selected)

    def show_key(self, name: str | None) -> None:
        with QSignalBlocker(self):
            if name is not None and self.findData(name) < 0:
                # A stored key that this platform lacks must survive editing the modifiers.
                self.addItem(KEYS[name].label, name)
            self.setCurrentIndex(0 if name is None else self.findData(name))

    def accept_text(self) -> None:
        """Select the key that was typed, or show the selected one again if there is none."""
        # Separators have an empty text, which must not be found.
        text = self.currentText().strip() or NO_KEY_LABEL
        index = self.currentIndex()
        # Layouts may label two keys alike; the selected one must not turn into the other.
        if text.casefold() != self.itemText(index).casefold():
            found = self.findText(text, Qt.MatchFlag.MatchFixedString)
            index = found if found >= 0 else index
        self.setCurrentIndex(index)
        self.setEditText(self.itemText(index))


class ShortcutFields(QWidget):
    """Show and edit the keys and the mode of a shortcut and the access needed to trigger it."""

    edited = Signal()
    access_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._layout: Mapping[str, str] = {}
        self._shown_keys: tuple[str, ...] = ()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel("Tastenkürzel:"))
        self.shortcut = _wrapped_label()
        layout.addWidget(self.shortcut)
        self.recorder = ShortcutRecorder()
        self.recorder.progress_changed.connect(self._show_progress)
        self.recorder.recorded.connect(self._take_over_recording)
        layout.addWidget(self.recorder)
        self.recording_error = _wrapped_label()
        self.recording_error.hide()
        layout.addWidget(self.recording_error)
        recording_hint = _wrapped_label()
        recording_hint.setText(RECORDING_HINT)
        layout.addWidget(recording_hint)

        modifiers = QGridLayout()
        self.modifiers: dict[str, QCheckBox] = {}
        for position, name in enumerate(MODIFIERS):
            # Naming the modifier once per row keeps both sides within the narrow sidebar.
            modifier, side = KEYS[name].label.rsplit(" ", 1)
            row, column = divmod(position, 2)
            if column == 0:
                modifiers.addWidget(QLabel(modifier), row, 0)
            checkbox = QCheckBox(side)
            checkbox.setAccessibleName(KEYS[name].label)
            checkbox.toggled.connect(self.edited)
            self.modifiers[name] = checkbox
            modifiers.addWidget(checkbox, row, column + 1)
        layout.addLayout(modifiers)

        layout.addWidget(QLabel("Taste (zum Suchen tippen):"))
        self.key = _KeySelector()
        self.key.setAccessibleName("Taste des Tastenkürzels")
        self.key.currentIndexChanged.connect(self.edited)
        layout.addWidget(self.key)
        self.layout_hint = _wrapped_label()
        self.layout_hint.setText(LAYOUT_HINT)
        layout.addWidget(self.layout_hint)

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

    def show_layout(self, layout: Mapping[str, str]) -> None:
        """Name keys by the given labels, or like a US keyboard if there are none."""
        self._layout = layout
        self.key.show_layout(layout)
        self.layout_hint.setVisible(not layout)
        self._show_progress()

    def show_shortcut(self, keys: tuple[str, ...], mode: str) -> None:
        self._shown_keys = keys
        self.recorder.cancel()
        self._show_progress()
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

    def _show_progress(self) -> None:
        """Show the modifiers held while recording, otherwise the shortcut that is set."""
        if held := self.recorder.held_modifiers:
            self.shortcut.setText(shortcut_label(held, self._layout) + " + …")
        else:
            label = shortcut_label(self._shown_keys, self._layout)
            self.shortcut.setText(label or "Keines festgelegt")
        self.recording_error.setText(self.recorder.error)
        self.recording_error.setVisible(bool(self.recorder.error))

    def _take_over_recording(self, keys: tuple[str, ...]) -> None:
        self.show_shortcut(keys, self.mode())
        self.edited.emit()


def _listed_keys(layout: Mapping[str, str]) -> list[Key]:
    """Group the keys of this platform except modifiers; sort layout-dependent ones by label."""
    groups: dict[str, list[Key]] = {}
    for key in KEYS.values():
        if key.available and key.name not in MODIFIERS:
            groups.setdefault(key.group, []).append(key)
    for keys in groups.values():
        if keys[0].name in LAYOUT_KEYS:
            keys.sort(key=lambda key: key_label(key.name, layout))
    return [key for keys in groups.values() for key in keys]


def _wrapped_label() -> QLabel:
    label = QLabel()
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    return label
