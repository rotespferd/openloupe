"""Record a shortcut by pressing it."""

import sys

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QKeyEvent
from PySide6.QtWidgets import QPushButton

from .keys import KEYS, MODIFIERS, in_table_order

IDLE_LABEL = "Tastenkürzel aufnehmen"
RECORDING_LABEL = "Tastenkürzel drücken …"
UNSUPPORTED_KEY_MESSAGE = "Diese Taste wird nicht unterstützt."

_ON_MAC = sys.platform == "darwin"
# macOS reports the position as virtual key code, other platforms as scan code.
_KEYS_BY_NATIVE_CODE = {
    key.mac_code if _ON_MAC else key.xkb_code: key.name
    for key in KEYS.values()
    if key.available
}
_KEY_EVENTS = (QEvent.Type.ShortcutOverride, QEvent.Type.KeyPress, QEvent.Type.KeyRelease)


def recorded_key(event: QKeyEvent) -> str | None:
    """Name the key by its position; Qt's key values depend on the layout."""
    # Under macOS, 0 is the key A and not a missing value.
    code = event.nativeVirtualKey() if _ON_MAC else event.nativeScanCode()
    return _KEYS_BY_NATIVE_CODE.get(code)


class ShortcutRecorder(QPushButton):
    """A click starts recording; a second click or losing the focus cancels it."""

    recorded = Signal(object)  # The keys as a tuple in table order.
    # Recording started or ended, or modifiers or error changed.
    progress_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(IDLE_LABEL, parent)
        # Clicking a button does not focus it on every platform.
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.recording = False
        self.error = ""
        self._held: set[str] = set()
        self._combination: tuple[str, ...] = ()
        self._ignore_repeats = False
        self.clicked.connect(self._toggle)

    @property
    def held_modifiers(self) -> tuple[str, ...]:
        return in_table_order(self._held)

    def cancel(self) -> None:
        if self.recording:
            self._set_recording(False)

    def event(self, event: QEvent) -> bool:
        # Handled here because QWidget.event() already uses Tab to move the focus.
        if event.type() in _KEY_EVENTS and self._consumes(event):
            if event.type() == QEvent.Type.KeyPress and not event.isAutoRepeat():
                self._press(recorded_key(event))
            elif event.type() == QEvent.Type.KeyRelease and not event.isAutoRepeat():
                self._release(recorded_key(event))
            # Accepting ShortcutOverride keeps the keys from triggering shortcuts of OpenLoupe.
            event.accept()
            return True
        return super().event(event)

    def focusOutEvent(self, event):
        self.cancel()
        super().focusOutEvent(event)

    def _consumes(self, event: QKeyEvent) -> bool:
        if self.recording:
            return True
        # The key that completed the recording may still be down. Its repetitions must not
        # move the focus or trigger anything either.
        if not event.isAutoRepeat():
            self._ignore_repeats = False
        return self._ignore_repeats

    def _toggle(self) -> None:
        self._set_recording(not self.recording)
        if self.recording:
            self.setFocus()

    def _set_recording(self, recording: bool) -> None:
        self.recording = recording
        self.error = ""
        self._held.clear()
        self._combination = ()
        self.setText(RECORDING_LABEL if recording else IDLE_LABEL)
        self.progress_changed.emit()

    def _press(self, key: str | None) -> None:
        if key is None:
            self.error = UNSUPPORTED_KEY_MESSAGE
            self.progress_changed.emit()
            return
        self.error = ""
        if key not in MODIFIERS:
            self._complete(in_table_order({*self._held, key}))
            return
        self._held.add(key)
        self._combination = self.held_modifiers
        self.progress_changed.emit()

    def _release(self, key: str | None) -> None:
        # A key that was already down when the recording started does not belong to it.
        if key not in self._held:
            return
        self._held.remove(key)
        if self._held:
            self.progress_changed.emit()
        else:
            self._complete(self._combination)

    def _complete(self, keys: tuple[str, ...]) -> None:
        self._set_recording(False)
        self._ignore_repeats = True
        self.recorded.emit(keys)
