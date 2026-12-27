"""Trigger shortcuts by touch or, after a countdown, for a test."""

from collections import defaultdict, deque

from PySide6.QtCore import QObject, QTimer, Signal

from .actions import ShortcutAction
from .keyboard import Access, Keyboard
from .runner import ActionResult

COUNTDOWN_S = 3
COUNTDOWN_STEP_MS = 1000

TRIGGERED = ActionResult(True, "Ausgelöst")


class ShortcutTrigger(QObject):
    """Own the keyboard and the running countdowns; an index identifies a button."""

    # Button index, triggered action, ActionResult.
    finished = Signal(int, object, object)
    status_changed = Signal(int, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.keyboard = Keyboard(self)
        self.keyboard.finished.connect(self._keys_sent)
        self._countdowns: dict[int, _Countdown] = {}
        # The keyboard reports every tap once and in order.
        self._sending: defaultdict[int, deque[ShortcutAction]] = defaultdict(deque)

    def touch(self, index: int, action: ShortcutAction) -> None:
        """Press and release the shortcut at once."""
        self._sending[index].append(action)
        self.keyboard.tap(index, action.keys)

    def test(self, index: int, action: ShortcutAction) -> None:
        """Leave time to switch to another program first, unless a countdown is running."""
        if index in self._countdowns:
            return
        if self.keyboard.access is not Access.GRANTED:
            self.touch(index, action)  # Reports the missing access without a countdown.
            return
        countdown = _Countdown(self)
        self._countdowns[index] = countdown
        countdown.remaining.connect(
            lambda seconds: self.status_changed.emit(index, f"Löst in {seconds} s aus …")
        )
        countdown.elapsed.connect(lambda: self._countdown_elapsed(index, action))
        countdown.begin()

    def forget(self, index: int) -> None:
        """Cancel the countdown of a button and release the keys it holds."""
        if (countdown := self._countdowns.pop(index, None)) is not None:
            countdown.cancel()
        self.keyboard.release(index)

    def shutdown(self) -> None:
        """Cancel all countdowns; returns once all keys are released."""
        for index in list(self._countdowns):
            self.forget(index)
        self.keyboard.shutdown()

    def _countdown_elapsed(self, index: int, action: ShortcutAction) -> None:
        self._countdowns.pop(index).cancel()
        self.touch(index, action)

    def _keys_sent(self, index: int, error: str) -> None:
        action = self._sending[index].popleft()
        self.finished.emit(index, action, ActionResult(False, error) if error else TRIGGERED)


class _Countdown(QObject):
    """Announce the remaining seconds, beginning at once, and then the end."""

    remaining = Signal(int)
    elapsed = Signal()

    def __init__(self, parent: QObject):
        super().__init__(parent)
        self._seconds = COUNTDOWN_S
        self._timer = QTimer(self)
        self._timer.setInterval(COUNTDOWN_STEP_MS)
        self._timer.timeout.connect(self._step)

    def begin(self) -> None:
        self._timer.start()
        self.remaining.emit(self._seconds)

    def cancel(self) -> None:
        self._timer.stop()
        self.deleteLater()

    def _step(self) -> None:
        self._seconds -= 1
        if self._seconds > 0:
            self.remaining.emit(self._seconds)
        else:
            self.elapsed.emit()
