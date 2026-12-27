"""Trigger shortcuts by touch or, after a countdown, for a test.

A button with the mode "hold" can be held by a touch and by a test at the same time. Its
keys are released once neither of them holds it.
"""

from collections import defaultdict, deque

from PySide6.QtCore import QObject, QTimer, Signal

from .actions import ShortcutAction
from .keyboard import Access, Keyboard
from .runner import ActionResult

COUNTDOWN_S = 3
COUNTDOWN_STEP_MS = 1000
TEST_HOLD_MS = 1000

TRIGGERED = ActionResult(True, "Ausgelöst")


class ShortcutTrigger(QObject):
    """Own the keyboard and what triggers it; an index identifies a button."""

    # Button index, triggered action, ActionResult.
    finished = Signal(int, object, object)
    status_changed = Signal(int, str)
    # A touch no longer holds the shortcut of this button, for whatever reason.
    hold_ended = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.keyboard = Keyboard(self)
        self.keyboard.finished.connect(self._keys_sent)
        self.keyboard.access_changed.connect(self._access_changed)
        self._countdowns: dict[int, _Countdown] = {}
        self._held_by_touch: set[int] = set()
        # The timers end the holding.
        self._held_by_test: dict[int, QTimer] = {}
        # The keyboard reports every press and tap once and in order.
        self._sending: defaultdict[int, deque[ShortcutAction]] = defaultdict(deque)

    def touch(self, index: int, action: ShortcutAction) -> None:
        """Trigger the shortcut once or, depending on its mode, hold it until release()."""
        if self.is_held(index):
            return
        if action.mode == "hold":
            self._held_by_touch.add(index)
        self._send(index, action)

    def release(self, index: int) -> None:
        """End the touch; a shortcut that is triggered once or held by a test is unaffected."""
        if index not in self._held_by_touch:
            return
        self._held_by_touch.remove(index)
        self._release_unheld(index)
        self.hold_ended.emit(index)

    def is_held(self, index: int) -> bool:
        """Tell whether a touch holds the shortcut."""
        return index in self._held_by_touch

    def test(self, index: int, action: ShortcutAction) -> None:
        """Leave time to switch to another program first, unless a test is running."""
        if index in self._countdowns or index in self._held_by_test:
            return
        if self.keyboard.access is not Access.GRANTED:
            self._send(index, action)  # Reports the missing access without a countdown.
            return
        countdown = _Countdown(self)
        self._countdowns[index] = countdown
        countdown.remaining.connect(
            lambda seconds: self.status_changed.emit(index, f"Löst in {seconds} s aus …")
        )
        countdown.elapsed.connect(lambda: self._countdown_elapsed(index, action))
        countdown.begin()

    def forget(self, index: int) -> None:
        """Cancel the test of a button and release the keys it holds."""
        if (countdown := self._countdowns.pop(index, None)) is not None:
            countdown.cancel()
        self._end_holding(index)
        self.keyboard.release(index)

    def shutdown(self) -> None:
        """Cancel all tests; returns once all keys are released."""
        for index in {*self._countdowns, *self._held_by_touch, *self._held_by_test}:
            self.forget(index)
        self.keyboard.shutdown()

    def _countdown_elapsed(self, index: int, action: ShortcutAction) -> None:
        self._countdowns.pop(index).cancel()
        if action.mode == "hold":
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(lambda: self._test_hold_elapsed(index))
            self._held_by_test[index] = timer
            timer.start(TEST_HOLD_MS)
        self._send(index, action)

    def _test_hold_elapsed(self, index: int) -> None:
        self._held_by_test.pop(index).deleteLater()
        self._release_unheld(index)

    def _send(self, index: int, action: ShortcutAction) -> None:
        self._sending[index].append(action)
        send = self.keyboard.press if action.mode == "hold" else self.keyboard.tap
        send(index, action.keys)

    def _release_unheld(self, index: int) -> None:
        if index not in self._held_by_touch and index not in self._held_by_test:
            self.keyboard.release(index)

    def _end_holding(self, index: int) -> None:
        """Forget who holds the shortcut, without releasing any keys."""
        if (timer := self._held_by_test.pop(index, None)) is not None:
            timer.stop()
            timer.deleteLater()
        if index in self._held_by_touch:
            self._held_by_touch.remove(index)
            self.hold_ended.emit(index)

    def _access_changed(self) -> None:
        # Without access, the keyboard holds nothing anymore.
        if self.keyboard.access is not Access.GRANTED:
            for index in {*self._held_by_touch, *self._held_by_test}:
                self._end_holding(index)

    def _keys_sent(self, index: int, error: str) -> None:
        action = self._sending[index].popleft()
        # A failed press holds nothing, but a later one may still be on its way.
        if error and not self._sending[index]:
            self._end_holding(index)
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
