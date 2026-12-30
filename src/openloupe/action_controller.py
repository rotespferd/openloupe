"""Connect touches, action execution, and what running actions show on buttons."""

from dataclasses import replace
from datetime import datetime

from PySide6.QtCore import QObject, QTimer, Signal

from .actions import Action, OutputAction, ShortcutAction, is_complete
from .config import KEY_COUNT, ButtonAppearance
from .keyboard import Keyboard
from .runner import ActionResult, ActionRunner
from .script_output import ScriptOutput, parse_output
from .shortcut_trigger import ShortcutTrigger

HIGHLIGHT_MS = 200
ERROR_MS = 3000
ERROR_TEXT = "Fehler"
# Without colors of its own, a failed run appears in the configured ones.
FAILED_OUTPUT = ScriptOutput(ERROR_TEXT)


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
        # What output buttons currently show; missing until their first result.
        self._outputs: dict[int, ScriptOutput] = {}
        self._stopped = False
        self._highlights = _TemporaryState(HIGHLIGHT_MS, self)
        self._highlights.changed.connect(self._highlight_changed)
        self._errors = _TemporaryState(ERROR_MS, self)
        self._errors.changed.connect(self.display_changed)
        self._runner = ActionRunner(self)
        self._runner.finished.connect(self._action_finished)
        self._refresh_timers = [self._create_refresh_timer(index) for index in range(KEY_COUNT)]
        self._shortcuts = ShortcutTrigger(self)
        self._shortcuts.finished.connect(self._action_finished)
        self._shortcuts.status_changed.connect(self._set_status)
        self._shortcuts.hold_ended.connect(self._hold_ended)

    @property
    def keyboard(self) -> Keyboard:
        return self._shortcuts.keyboard

    def start(self) -> None:
        """Run all output scripts now and from then on in their intervals.

        Buttons with shortcuts need keyboard access, which is taken up here and not by a touch.
        Where the system can tell without asking, a missing access is only reported; it is
        requested when a shortcut is set up.
        """
        if any(isinstance(action, ShortcutAction) for action in self.actions):
            self.keyboard.restore_access()
        for index in range(KEY_COUNT):
            self._start_refreshing(index)

    def touch(self, index: int) -> None:
        """React to a touch on the device; without a startable action nothing happens."""
        # Touches may still be queued by the device thread when the application closes.
        if self._stopped or not is_complete(self.actions[index]):
            return
        if self._shortcuts.is_held(index):
            return  # Another finger on the same button.
        self._highlights.begin(index)
        if self.vibration:
            self.vibration_requested.emit()
        action = self.actions[index]
        if isinstance(action, ShortcutAction):
            self._shortcuts.touch(index, action)
        else:
            self.execute(index)

    def release(self, index: int) -> None:
        """React to the end of a touch, which matters only to a shortcut that is held."""
        self._shortcuts.release(index)

    def execute(self, index: int) -> None:
        """Run the action unless its script is still running; shortcuts wait for a countdown."""
        action = self.actions[index]
        if isinstance(action, ShortcutAction):
            if is_complete(action):
                self._shortcuts.test(index, action)
        elif self._runner.run(index, action):
            self._set_status(index, "Läuft …")
            if isinstance(action, OutputAction):
                self._refresh_timers[index].start(action.interval * 1000)

    def set_action(self, index: int, action: Action) -> None:
        """Assign an action and drop the state of the previous one.

        Its process continues unless it is an output script. A new output script starts at once.
        The first shortcut of a button asks for keyboard access, so that touching it does not.
        """
        shortcut_added = isinstance(action, ShortcutAction) and not isinstance(
            self.actions[index], ShortcutAction
        )
        output_involved = isinstance(action, OutputAction) or isinstance(
            self.actions[index], OutputAction
        )
        self._runner.forget(index)
        self._shortcuts.forget(index)
        self._refresh_timers[index].stop()
        self._outputs.pop(index, None)
        self.actions = self.actions[:index] + (action,) + self.actions[index + 1 :]
        self._set_status(index, "")
        self._errors.end(index)
        if output_involved:
            self.display_changed.emit(index)
        self._start_refreshing(index)
        if shortcut_added:
            self.keyboard.request_access()

    def displayed_appearance(self, index: int, appearance: ButtonAppearance) -> ButtonAppearance:
        """Return what the button shows instead of its configured appearance, if anything."""
        if self.display_error(index):
            return replace(appearance, text=ERROR_TEXT, icon=None)
        if not isinstance(self.actions[index], OutputAction):
            return appearance
        output = self._outputs.get(index, ScriptOutput())
        return replace(
            appearance,
            text=output.text,
            icon=None,
            background=output.background or appearance.background,
            foreground=output.foreground or appearance.foreground,
        )

    def status(self, index: int) -> str:
        """Return the latest result or error cause, or an empty string."""
        return self._status.get(index, "")

    def highlighted(self, index: int) -> bool:
        """Tell whether the button lights up: briefly, but at least as long as it is held."""
        return self._highlights.is_active(index) or self._shortcuts.is_held(index)

    def display_error(self, index: int) -> bool:
        return self._errors.is_active(index)

    def shutdown(self) -> None:
        """Ignore further touches and results, end output scripts, and release all keys."""
        self._stopped = True
        self._shortcuts.shutdown()  # First, because ending scripts may take a moment.
        for timer in self._refresh_timers:
            timer.stop()
        self._runner.shutdown()
        self._highlights.stop_all()
        self._errors.stop_all()

    def _action_finished(self, index: int, action: Action, result: ActionResult) -> None:
        # Results of the keyboard thread may still be queued when the application closes.
        if self._stopped or action != self.actions[index]:
            return
        if isinstance(action, OutputAction):
            self._output_finished(index, result)
        elif result.ok:
            self._set_status(index, result.message)
            self._errors.end(index)
        else:
            self._set_status(index, f"Fehler: {result.message}")
            if isinstance(action, ShortcutAction) and action.mode == "hold":
                self._highlights.end(index)  # Lighting up would mean that it is held.
            self._errors.begin(index)

    def _highlight_changed(self, index: int) -> None:
        if not self._shortcuts.is_held(index):
            self.display_changed.emit(index)

    def _hold_ended(self, index: int) -> None:
        if not self._stopped and not self._highlights.is_active(index):
            self.display_changed.emit(index)

    def _create_refresh_timer(self, index: int) -> QTimer:
        timer = QTimer(self)
        # A run that is still in progress makes the runner skip this one.
        timer.timeout.connect(lambda: self._runner.run(index, self.actions[index]))
        return timer

    def _start_refreshing(self, index: int) -> None:
        if isinstance(self.actions[index], OutputAction):
            self.execute(index)

    def _output_finished(self, index: int, result: ActionResult) -> None:
        if result.ok:
            output = parse_output(result.output)
            finished_at = datetime.now().strftime("%H:%M:%S")
            status = "\n".join((f"Aktualisiert um {finished_at}", *output.warnings))
        else:
            output = FAILED_OUTPUT
            status = f"Fehler: {result.message}"
        # Rendering is the expensive part of a run, and most runs change nothing.
        if output != self._outputs.get(index):
            self._outputs[index] = output
            self.display_changed.emit(index)
        self._set_status(index, status)

    def _set_status(self, index: int, status: str) -> None:
        if status != self.status(index):
            self._status[index] = status
            self.status_changed.emit(index)
