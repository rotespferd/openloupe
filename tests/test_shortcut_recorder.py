import pytest
from key_events import UNKNOWN_SCAN_CODE, press, release, send_key
from PySide6.QtCore import QEvent, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QLineEdit, QVBoxLayout, QWidget

from openloupe.keys import KEYS
from openloupe.shortcut_recorder import (
    IDLE_LABEL,
    RECORDING_LABEL,
    UNSUPPORTED_KEY_MESSAGE,
    ShortcutRecorder,
)


@pytest.fixture
def recorder(app):
    """A recorder that was clicked, next to a field that can take the focus."""
    window = QWidget()
    layout = QVBoxLayout(window)
    recorder = ShortcutRecorder()
    recorder.results = []
    recorder.recorded.connect(recorder.results.append)
    layout.addWidget(recorder)
    recorder.other = QLineEdit()
    layout.addWidget(recorder.other)
    window.show()
    window.activateWindow()
    assert QTest.qWaitForWindowActive(window)
    QTest.mouseClick(recorder, Qt.MouseButton.LeftButton)
    assert recorder.recording
    assert recorder.text() == RECORDING_LABEL
    yield recorder
    window.close()


def test_key_completes_the_recording_with_the_held_modifiers(recorder):
    press(recorder, "ShiftLeft")
    press(recorder, "ControlLeft")
    assert recorder.held_modifiers == ("ControlLeft", "ShiftLeft")
    assert recorder.results == []
    press(recorder, "KeyK")
    assert recorder.results == [("ControlLeft", "ShiftLeft", "KeyK")]
    assert not recorder.recording
    assert recorder.text() == IDLE_LABEL


def test_released_modifier_does_not_belong_to_the_key(recorder):
    press(recorder, "ControlLeft")
    press(recorder, "AltLeft")
    release(recorder, "ControlLeft")
    press(recorder, "F13")
    assert recorder.results == [("AltLeft", "F13")]


def test_right_alt_alone_is_recorded_when_released(recorder):
    press(recorder, "AltRight")
    assert recorder.results == []
    release(recorder, "AltRight")
    assert recorder.results == [("AltRight",)]


def test_modifiers_held_together_are_recorded_when_the_last_is_released(recorder):
    press(recorder, "MetaLeft")
    press(recorder, "ShiftRight")
    release(recorder, "MetaLeft")
    assert recorder.results == []
    release(recorder, "ShiftRight")
    assert recorder.results == [("ShiftRight", "MetaLeft")]


@pytest.mark.parametrize(
    "name, qt_key",
    [
        ("Tab", Qt.Key.Key_Tab),
        ("Escape", Qt.Key.Key_Escape),
        ("Enter", Qt.Key.Key_Return),
        ("Space", Qt.Key.Key_Space),
    ],
)
def test_keys_with_a_meaning_in_dialogs_are_only_recorded(recorder, name, qt_key):
    press(recorder, name, qt_key=qt_key)
    press(recorder, name, qt_key=qt_key, repeat=True)
    release(recorder, name, qt_key=qt_key)
    assert recorder.results == [(name,)]
    assert recorder.hasFocus()
    assert not recorder.recording


def test_tab_moves_the_focus_again_after_the_recording(recorder):
    press(recorder, "Tab", qt_key=Qt.Key.Key_Tab)
    release(recorder, "Tab", qt_key=Qt.Key.Key_Tab)
    press(recorder, "Tab", qt_key=Qt.Key.Key_Tab)
    assert recorder.other.hasFocus()


def test_shortcuts_of_the_application_are_overridden_only_while_recording(recorder):
    assert send_key(recorder, QEvent.Type.ShortcutOverride, 24)
    recorder.cancel()
    assert not send_key(recorder, QEvent.Type.ShortcutOverride, 24)


def test_repetitions_and_keys_pressed_before_the_recording_are_ignored(recorder):
    press(recorder, "KeyA", repeat=True)
    release(recorder, "AltRight")
    press(recorder, "AltRight")
    release(recorder, "AltRight", repeat=True)
    assert recorder.recording
    assert recorder.results == []


def test_unknown_key_is_named_and_the_recording_continues(recorder):
    send_key(recorder, QEvent.Type.KeyPress, UNKNOWN_SCAN_CODE)
    send_key(recorder, QEvent.Type.KeyRelease, UNKNOWN_SCAN_CODE)
    assert recorder.error == UNSUPPORTED_KEY_MESSAGE
    assert recorder.results == []
    press(recorder, "KeyA")
    assert recorder.error == ""
    assert recorder.results == [("KeyA",)]


def test_second_click_cancels(recorder):
    press(recorder, "ControlLeft")
    QTest.mouseClick(recorder, Qt.MouseButton.LeftButton)
    assert not recorder.recording
    release(recorder, "ControlLeft")
    assert recorder.results == []


def test_losing_the_focus_cancels(recorder):
    press(recorder, "ControlLeft")
    recorder.other.setFocus()
    assert not recorder.recording
    assert recorder.text() == IDLE_LABEL
    assert recorder.held_modifiers == ()
    assert recorder.results == []


def test_virtual_key_zero_is_the_key_a(recorder):
    # macOS reports the key A as virtual key 0, which must not count as missing.
    send_key(recorder, QEvent.Type.KeyPress, KEYS["KeyA"].xkb_code, 0)
    assert recorder.results == [("KeyA",)]
