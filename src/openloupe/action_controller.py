"""Connect touches, action execution, and the temporary feedback shown on buttons."""

from PySide6.QtCore import QObject, QTimer, Signal

from .actions import Action, is_complete
from .config import KEY_COUNT
from .runner import ActionResult, ActionRunner

HIGHLIGHT_MS = 200
ERROR_MS = 3000


class _TemporaryState(QObject):
    """A state per button that ends by itself after a fixed duration."""

    changed = Signal(int)

    def __init__(self, duration: int, parent: QObject):
        super().__init__(parent)
        self._timers = [self._create_timer(index, duration) for index in range(KEY_COUNT)]

    def _create_timer(self, index: int, duration: int) -> QTimer:
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.setInterval(duration)
        timer.timeout.connect(lambda: self.changed.emit(index))
        return timer

    def is_active(self, index: int) -> bool:
        return self._timers[index].isActive()

    def begin(self, index: int) -> None:
        """Enter the state or restart its duration."""
        was_active = self.is_active(index)
        self._timers[index].start()
        if not was_active:
            self.changed.emit(index)

    def end(self, index: int) -> None:
        if self.is_active(index):
            self._timers[index].stop()
            self.changed.emit(index)

    def stop_all(self) -> None:
        for timer in self._timers:
            timer.stop()


class ActionController(QObject):
    """Own the assigned actions and everything about them that is never saved."""

    display_changed = Signal(int)
    status_changed = Signal(int)
    vibration_requested = Signal()

    def __init__(self, actions: tuple[Action, ...], vibration: bool, parent=None):
        super().__init__(parent)
        self.actions = actions
        self.vibration = vibration
        self._status: dict[int, str] = {}
        self._stopped = False
        self._highlights = _TemporaryState(HIGHLIGHT_MS, self)
        self._highlights.changed.connect(self.display_changed)
        self._errors = _TemporaryState(ERROR_MS, self)
        self._errors.changed.connect(self.display_changed)
        self._runner = ActionRunner(self)
        self._runner.finished.connect(self._action_finished)

    def touch(self, index: int) -> None:
        """React to a touch on the device; without a startable action nothing happens."""
        # Touches may still be queued by the device thread when the application closes.
        if self._stopped or not is_complete(self.actions[index]):
            return
        self._highlights.begin(index)
        if self.vibration:
            self.vibration_requested.emit()
        self.execute(index)

    def execute(self, index: int) -> None:
        """Run the action unless its script is still running."""
        if self._runner.run(index, self.actions[index]):
            self._set_status(index, "Läuft …")

    def set_action(self, index: int, action: Action) -> None:
        """Assign an action and drop the state of the previous one; its process continues."""
        self._runner.forget(index)
        self.actions = self.actions[:index] + (action,) + self.actions[index + 1 :]
        self._set_status(index, "")
        self._errors.end(index)

    def status(self, index: int) -> str:
        """Return the latest result or error cause, or an empty string."""
        return self._status.get(index, "")

    def highlighted(self, index: int) -> bool:
        return self._highlights.is_active(index)

    def display_error(self, index: int) -> bool:
        return self._errors.is_active(index)

    def shutdown(self) -> None:
        """Ignore further touches and results without ending started processes."""
        self._stopped = True
        self._runner.shutdown()
        self._highlights.stop_all()
        self._errors.stop_all()

    def _action_finished(self, index: int, action: Action, result: ActionResult) -> None:
        if action != self.actions[index]:
            return
        if result.ok:
            self._set_status(index, result.message)
            self._errors.end(index)
        else:
            self._set_status(index, f"Fehler: {result.message}")
            self._errors.begin(index)

    def _set_status(self, index: int, status: str) -> None:
        if status != self.status(index):
            self._status[index] = status
            self.status_changed.emit(index)
