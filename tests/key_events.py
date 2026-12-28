"""Send key events with scan codes, which QTest cannot do."""

from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtGui import QKeyEvent

from openloupe.keys import KEYS

UNKNOWN_SCAN_CODE = 700


def send_key(widget, event_type, scan_code, qt_key=Qt.Key.Key_unknown, repeat=False):
    """Return whether the widget accepted the event."""
    event = QKeyEvent(
        event_type, qt_key, Qt.KeyboardModifier.NoModifier, scan_code, 0, 0, "", repeat
    )
    QCoreApplication.sendEvent(widget, event)
    return event.isAccepted()


def press(widget, name, **options):
    send_key(widget, QEvent.Type.KeyPress, KEYS[name].linux_code + 8, **options)


def release(widget, name, **options):
    send_key(widget, QEvent.Type.KeyRelease, KEYS[name].linux_code + 8, **options)
