"""Send key events with native key codes, which QTest cannot do."""

from PySide6.QtCore import QCoreApplication, QEvent, Qt
from PySide6.QtGui import QKeyEvent

from openloupe.keys import KEYS

UNKNOWN_SCAN_CODE = 700


def send_key(
    widget, event_type, scan_code, virtual_key=None, qt_key=Qt.Key.Key_unknown, repeat=False
):
    """Return whether the widget accepted the event.

    Linux reports keys by scan code and macOS by virtual key, which defaults to the scan code.
    """
    if virtual_key is None:
        virtual_key = scan_code
    event = QKeyEvent(
        event_type, qt_key, Qt.KeyboardModifier.NoModifier, scan_code, virtual_key, 0, "", repeat
    )
    QCoreApplication.sendEvent(widget, event)
    return event.isAccepted()


def press(widget, name, **options):
    send_key(widget, QEvent.Type.KeyPress, KEYS[name].xkb_code, KEYS[name].mac_code, **options)


def release(widget, name, **options):
    send_key(widget, QEvent.Type.KeyRelease, KEYS[name].xkb_code, KEYS[name].mac_code, **options)
