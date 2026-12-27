import json
import threading
from dataclasses import replace

import pytest
from fake_device import FakeDevice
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

TAPPED_A = [("KeyA", True), ("KeyA", False)]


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
    assert editor.interval_fields.isHidden()
    assert fields.mode_selector.currentText() == "Einmal"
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


def test_mode_is_chosen_per_button_and_survives_a_restart(window, fields, app):
    choose_key(fields, "KeyA")
    fields.mode_selector.setCurrentIndex(1)
    assert fields.mode_selector.currentText() == "Halten, solange berührt"
    assert window.actions[0] == ShortcutAction(("KeyA",), "hold")
    window.set_action(1, ShortcutAction(("KeyB",)))
    window.select_key(1)
    assert fields.mode_selector.currentText() == "Einmal"
    window.close()
    restored = MainWindow(window.config_path, load_config(window.config_path))
    try:
        assert restored.actions == window.actions
        shown = restored.action_editor.shortcut_fields.mode_selector
        assert shown.currentText() == "Halten, solange berührt"
    finally:
        restored.close()
        app.processEvents()


def test_changed_mode_and_closing_release_a_held_shortcut(
    window, fields, keyboard_backend, wait_until
):
    wait_until(lambda: window.action_controller.keyboard.access is Access.GRANTED)
    held = ShortcutAction(("KeyA",), "hold")
    window.set_action(0, held)
    window.worker.touched.emit(0)
    wait_until(lambda: keyboard_backend.sent == [("KeyA", True)])
    fields.mode_selector.setCurrentIndex(0)
    wait_until(lambda: keyboard_backend.sent == TAPPED_A)
    window.set_action(0, held)
    window.worker.touched.emit(0)
    wait_until(lambda: keyboard_backend.sent == [*TAPPED_A, ("KeyA", True)])
    window.close()
    assert keyboard_backend.sent == TAPPED_A * 2


def test_unplugging_the_device_releases_a_held_shortcut(
    connect_to, app, tmp_path, keyboard_backend, wait_until
):
    touched, unplugged = threading.Event(), threading.Event()

    class Device(FakeDevice):
        def poll(self):
            if touched.is_set() and not self.touches:
                touched.clear()
                self.touches.append(protocol.TouchEvent(0, True))
            if unplugged.wait(0.01):
                raise protocol.DeviceError("unplugged")

    connect_to(Device)
    actions = (ShortcutAction(("KeyA",), "hold"), *DEFAULT_CONFIGURATION.actions[1:])
    window = MainWindow(tmp_path / "config.json", replace(DEFAULT_CONFIGURATION, actions=actions))
    try:
        wait_until(lambda: window.action_controller.keyboard.access is Access.GRANTED)
        touched.set()
        wait_until(lambda: keyboard_backend.sent == [("KeyA", True)])
        QTest.qWait(300)
        assert window.action_controller.highlighted(0)
        unplugged.set()
        wait_until(lambda: keyboard_backend.sent == TAPPED_A)
        assert not window.action_controller.highlighted(0)
    finally:
        window.close()
        app.processEvents()


@pytest.mark.parametrize("selector", ["key", "mode_selector"])
def test_wheel_over_the_selectors_keeps_the_shortcut(window, fields, app, selector):
    choose_key(fields, "KeyL")
    selector = getattr(fields, selector)
    event = QWheelEvent(
        QPointF(5, 5),
        selector.mapToGlobal(QPointF(5, 5)),
        QPoint(),
        QPoint(0, -120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    app.sendEvent(selector, event)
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
    assert keyboard_backend.sent == TAPPED_A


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
