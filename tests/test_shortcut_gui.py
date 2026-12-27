import json
from dataclasses import replace

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QScrollArea

from openloupe import protocol, shortcut_trigger
from openloupe.actions import NoAction, ShortcutAction
from openloupe.config import DEFAULT_CONFIGURATION, load_config, save_config
from openloupe.gui import MainWindow
from openloupe.keyboard import Access
from openloupe.keyboard_types import KeyboardError, KeyboardUnsupported


@pytest.fixture
def fields(window):
    """The shortcut fields of the first button after choosing the action."""
    selector = window.action_editor.type
    selector.setCurrentIndex(selector.findData("shortcut"))
    return window.action_editor.shortcut_fields


def choose_key(fields, name):
    fields.key.setCurrentIndex(fields.key.findData(name))


def test_shortcut_is_composed_without_pressing_it(window, fields):
    editor = window.action_editor
    assert window.actions[0] == ShortcutAction()
    assert not fields.isHidden()
    assert editor.program_fields.isHidden() and editor.script_fields.isHidden()
    assert not editor.run.isEnabled()
    assert "mindestens eine Taste" in editor.status.text()
    fields.modifiers["MetaLeft"].click()
    choose_key(fields, "KeyL")
    assert window.actions[0] == ShortcutAction(("MetaLeft", "KeyL"))
    assert fields.shortcut.text() == "Meta links + L"
    assert editor.run.isEnabled()
    choose_key(fields, None)
    assert window.actions[0] == ShortcutAction(("MetaLeft",))
    fields.modifiers["MetaLeft"].click()
    assert window.actions[0] == ShortcutAction()


def test_fields_fit_into_the_sidebar(window, fields, app):
    window.show()
    app.processEvents()
    scroll = window.sidebar.findChild(QScrollArea)
    assert scroll.horizontalScrollBar().maximum() == 0


def test_key_is_found_by_typing(window, fields):
    text = fields.key.lineEdit()
    text.selectAll()
    QTest.keyClicks(text, "f13")
    QTest.keyClick(text, Qt.Key.Key_Return)
    assert window.actions[0] == ShortcutAction(("F13",))
    assert text.text() == "F13"
    text.selectAll()
    QTest.keyClicks(text, "gibt es nicht")
    QTest.keyClick(text, Qt.Key.Key_Return)
    assert window.actions[0] == ShortcutAction(("F13",))
    assert text.text() == "F13"


def test_cleared_key_field_removes_the_key(window, fields):
    choose_key(fields, "KeyL")
    fields.key.lineEdit().selectAll()
    QTest.keyClick(fields.key.lineEdit(), Qt.Key.Key_Delete)
    QTest.keyClick(fields.key.lineEdit(), Qt.Key.Key_Return)
    assert window.actions[0] == ShortcutAction()
    assert fields.key.currentText() == "Keine"


def test_typed_key_belongs_to_the_button_it_was_typed_for(window, fields):
    fields.key.setEditText("Leertaste")
    window.select_key(1)
    assert window.actions[0] == ShortcutAction(("Space",))
    assert window.actions[1] == NoAction()


def test_editing_keeps_the_mode_of_a_stored_shortcut(window):
    window.set_action(0, ShortcutAction(("KeyA",), "hold"))
    window.action_editor.shortcut_fields.modifiers["AltRight"].click()
    assert window.actions[0] == ShortcutAction(("AltRight", "KeyA"), "hold")


def test_wheel_over_key_list_keeps_shortcut(window, fields, app):
    choose_key(fields, "KeyL")
    event = QWheelEvent(
        QPointF(5, 5),
        fields.key.mapToGlobal(QPointF(5, 5)),
        QPoint(),
        QPoint(0, -120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    app.sendEvent(fields.key, event)
    assert window.actions[0] == ShortcutAction(("KeyL",))


def test_access_can_be_requested_again_after_a_refusal(window, keyboard_backend, wait_until):
    keyboard_backend.open_error = KeyboardError("Abgelehnt")
    selector = window.action_editor.type
    selector.setCurrentIndex(selector.findData("shortcut"))
    fields = window.action_editor.shortcut_fields
    assert fields.request_access.isHidden()
    wait_until(lambda: fields.access.text() == "Abgelehnt")
    assert not fields.request_access.isHidden()
    keyboard_backend.open_error = None
    fields.request_access.click()
    wait_until(lambda: window.action_controller.keyboard.access is Access.GRANTED)
    assert fields.request_access.isHidden()


def test_unsupported_environment_is_named_without_offering_access(
    window, keyboard_backend, wait_until
):
    keyboard_backend.open_error = KeyboardUnsupported()
    window.set_action(0, ShortcutAction(("KeyA",)))
    fields = window.action_editor.shortcut_fields
    wait_until(lambda: "nicht unterstützt" in fields.access.text())
    assert fields.request_access.isHidden()


def test_run_counts_down_without_a_device(
    window, fields, keyboard_backend, monkeypatch, wait_until
):
    monkeypatch.setattr(shortcut_trigger, "COUNTDOWN_STEP_MS", 20)
    wait_until(lambda: window.action_controller.keyboard.access is Access.GRANTED)
    choose_key(fields, "KeyA")
    window.action_editor.run.click()
    assert window.action_editor.status.text() == "Löst in 3 s aus …"
    wait_until(lambda: window.action_editor.status.text() == "Ausgelöst")
    assert keyboard_backend.sent == [("KeyA", True), ("KeyA", False)]


def test_opening_and_closing_requests_access_only_with_shortcuts_and_never_writes(
    app, tmp_path, monkeypatch, keyboard_backend, wait_until
):
    monkeypatch.setattr(protocol, "discover", lambda: [])
    path = tmp_path / "config.json"
    for action, opened in ((NoAction(), 0), (ShortcutAction(("F13",), "hold"), 1)):
        actions = (action, *DEFAULT_CONFIGURATION.actions[1:])
        save_config(path, replace(DEFAULT_CONFIGURATION, actions=actions))
        # Different formatting reveals whether the file is written again.
        path.write_text(json.dumps(json.loads(path.read_text())))
        original = path.read_bytes()
        window = MainWindow(path, load_config(path))
        wait_until(lambda expected=opened: keyboard_backend.opened == expected)
        window.select_key(1)
        window.close()
        assert path.read_bytes() == original
    app.processEvents()
