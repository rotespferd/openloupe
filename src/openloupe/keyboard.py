"""Press keys in other programs without blocking the user interface.

One thread owns the access and works off all commands in order, so that a release can
never overtake its press.
"""

import contextlib
import queue
import sys
import threading
import time
from collections.abc import Callable

from PySide6.QtCore import QObject, QThread, Signal

from .held_keys import HeldKeys
from .keyboard_types import (
    UNSUPPORTED_MESSAGE,
    Access,
    KeyboardBackend,
    KeyboardError,
    KeyboardSessionLost,
    KeyboardUnsupported,
)

__all__ = ["Access", "Keyboard"]

_backend_type: Callable[[threading.Event], KeyboardBackend] | None
if sys.platform == "linux":
    from .keyboard_portal import PortalBackend

    _backend_type = PortalBackend
elif sys.platform == "darwin":
    from .keyboard_macos import MacBackend

    _backend_type = MacBackend
else:
    _backend_type = None

TAP_S = 0.03
# How late an access ended by the system is noticed while no keys are sent.
PROCESS_INTERVAL_S = 0.25

MISSING_MESSAGE = "OpenLoupe darf noch keine Tasten auslösen."
REQUESTING_MESSAGE = "Freigabe wird angefragt. Bitte im Dialog des Systems zustimmen."
GRANTED_MESSAGE = "OpenLoupe darf Tasten auslösen."


class Keyboard(QObject):
    """The only way for the application to press keys.

    An owner is the index of the button that presses or holds keys.
    """

    access_changed = Signal()
    # Owner and error message after each press and tap, in order; empty means success.
    finished = Signal(int, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.access = Access.MISSING
        self.access_message = MISSING_MESSAGE
        self._worker: _KeyboardWorker | None = None

    def request_access(self) -> None:
        """Ask the system for access, unless it is already granted or being requested."""
        self._open(ask=True)

    def restore_access(self) -> None:
        """Take up an access the system has kept, asking only if it cannot tell otherwise.

        Without access, it is checked again from time to time where the platform allows.
        """
        self._open(ask=False)

    def _open(self, ask: bool) -> None:
        if self.access in (Access.REQUESTING, Access.GRANTED):
            return
        if _backend_type is None:
            self._set_access(Access.UNSUPPORTED, UNSUPPORTED_MESSAGE)
            return
        if self._worker is None:
            self._worker = _KeyboardWorker(_backend_type, self)
            self._worker.access_changed.connect(self._set_access)
            self._worker.completed.connect(self.finished)
            self._worker.start()
        self._set_access(Access.REQUESTING, REQUESTING_MESSAGE)
        self._worker.submit(lambda worker=self._worker: worker.open(ask))

    def press(self, owner: int, keys: tuple[str, ...]) -> None:
        """Hold the keys until release(); keys shared with other owners stay pressed."""
        if self._can_send(owner):
            self._worker.submit(lambda worker=self._worker: worker.press(owner, keys))

    def tap(self, owner: int, keys: tuple[str, ...]) -> None:
        """Press the keys and release them at once."""
        if self._can_send(owner):
            self._worker.submit(lambda worker=self._worker: worker.tap(owner, keys))

    def release(self, owner: int) -> None:
        """Release what the owner holds, if anything."""
        if self._worker is not None:
            self._worker.submit(lambda worker=self._worker: worker.release(owner))

    def shutdown(self) -> None:
        """Release all keys and end the access; returns once both are done."""
        if self._worker is not None:
            self._worker.stop()
            self._worker.wait()

    def _can_send(self, owner: int) -> bool:
        if self.access is Access.GRANTED:
            return True
        self.finished.emit(owner, self.access_message)
        return False

    def _set_access(self, access: Access, message: str) -> None:
        self.access = access
        self.access_message = message
        self.access_changed.emit()


class _KeyboardWorker(QThread):
    """Own the backend. Everything except submit() and stop() runs in this thread."""

    access_changed = Signal(object, str)
    completed = Signal(int, str)

    def __init__(self, backend_type: Callable[[threading.Event], KeyboardBackend], parent=None):
        super().__init__(parent)
        self._stop = threading.Event()
        self._commands: queue.SimpleQueue[Callable[[], None]] = queue.SimpleQueue()
        self._backend = backend_type(self._stop)
        self._held = HeldKeys(self._backend.send)
        self._is_open = False
        # Set while an access is missing that the backend can check for again.
        self._next_recheck: float | None = None

    def submit(self, command: Callable[[], None]) -> None:
        self._commands.put(command)

    def stop(self) -> None:
        self._stop.set()
        self.submit(lambda: None)  # Wakes the thread up.

    def run(self) -> None:
        try:
            while not self._stop.is_set():
                with contextlib.suppress(queue.Empty):
                    self._commands.get(timeout=PROCESS_INTERVAL_S)()
                self._notice_lost_access()
                self._recheck_missing_access()
        finally:
            self._held.release_all()
            self._backend.close()

    def open(self, ask: bool) -> None:
        try:
            self._backend.open(ask)
        except KeyboardError as error:
            self._backend.close()
            unsupported = isinstance(error, KeyboardUnsupported)
            if not unsupported:
                self._schedule_recheck()
            access = Access.UNSUPPORTED if unsupported else Access.MISSING
            self.access_changed.emit(access, str(error))
        else:
            self._opened()

    def press(self, owner: int, keys: tuple[str, ...]) -> None:
        self._report(owner, lambda: self._held.press(owner, keys))

    def tap(self, owner: int, keys: tuple[str, ...]) -> None:
        def press_and_release():
            self._held.press(owner, keys)
            time.sleep(TAP_S)
            self._held.release(owner)

        self._report(owner, press_and_release)

    def release(self, owner: int) -> None:
        # Nobody waits for this result. A lost access is noticed right afterwards.
        with contextlib.suppress(KeyboardError):
            self._held.release(owner)

    def _report(self, owner: int, send: Callable[[], None]) -> None:
        # The access may have ended after the command was submitted.
        if not self._is_open:
            self.completed.emit(owner, MISSING_MESSAGE)
            return
        try:
            send()
        except KeyboardError as error:
            self.completed.emit(owner, str(error))
        else:
            self.completed.emit(owner, "")

    def _opened(self) -> None:
        self._is_open = True
        self._next_recheck = None
        self.access_changed.emit(Access.GRANTED, GRANTED_MESSAGE)

    def _schedule_recheck(self) -> None:
        if (interval := self._backend.recheck_interval_s) is not None:
            self._next_recheck = time.monotonic() + interval

    def _recheck_missing_access(self) -> None:
        """Notice an access granted outside OpenLoupe, without asking the user again."""
        if self._next_recheck is None or time.monotonic() < self._next_recheck:
            return
        try:
            self._backend.open(ask=False)
        except KeyboardError:
            self._backend.close()
            self._schedule_recheck()
        else:
            self._opened()

    def _notice_lost_access(self) -> None:
        if not self._is_open:
            return
        try:
            self._backend.process()
        except KeyboardSessionLost as error:
            self._is_open = False
            self._held.discard()
            self._backend.close()
            self._schedule_recheck()
            self.access_changed.emit(Access.MISSING, str(error))
