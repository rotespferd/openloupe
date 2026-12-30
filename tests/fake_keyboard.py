"""Stand-in for the platform's keyboard access; it only records and never sends keys."""

import threading

from openloupe.keyboard_types import KeyboardError, KeyboardSessionLost


class FakeKeyboardBackend:
    def __init__(self):
        self.recheck_interval_s = None
        self.sent = []
        self.opened = 0
        self.asked = 0
        self.closed = 0
        self.open_error = None
        self.failing_keys = set()
        self.lost = False
        # Cleared to imitate a system dialog that is still waiting for the user.
        self.answered = threading.Event()
        self.answered.set()
        self._stop = threading.Event()

    def __call__(self, stop):
        """Take the place of the backend class."""
        self._stop = stop
        return self

    def open(self, ask):
        self.opened += 1
        self.asked += ask
        while not self.answered.wait(0.01):
            if self._stop.is_set():
                raise KeyboardError("Abgebrochen")
        if self.open_error is not None:
            raise self.open_error
        self.lost = False

    def send(self, key, pressed):
        if self.lost:
            raise KeyboardSessionLost("Freigabe beendet")
        if key in self.failing_keys:
            raise KeyboardError(f"{key} fehlgeschlagen")
        self.sent.append((key, pressed))

    def process(self):
        if self.lost:
            raise KeyboardSessionLost("Freigabe beendet")

    def close(self):
        self.closed += 1
