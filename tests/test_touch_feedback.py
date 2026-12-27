import threading
from dataclasses import replace

import pytest
from fake_device import FakeDevice

from openloupe import action_controller
from openloupe.actions import ProgramAction, ScriptAction
from openloupe.config import (
    DEFAULT_ACTIONS,
    DEFAULT_BUTTONS,
    ButtonAppearance,
    Configuration,
    load_config,
)
from openloupe.gui import MainWindow
from openloupe.protocol import TouchEvent
from openloupe.rendering import render_button

APPEARANCE = ButtonAppearance(background="#C0E0FF", text="Start", icon="phosphor:house")


@pytest.fixture
def short_error(monkeypatch):
    """Request before the window, which reads the duration when it is created."""
    monkeypatch.setattr(action_controller, "ERROR_MS", 150)


@pytest.fixture
def assign(window):
    """Give button 7 an appearance and an action and save both."""

    def assign_and_save(action):
        window.set_button(7, APPEARANCE)
        window.set_action(7, action)
        window.select_key(7)
        window.save_timer.stop()
        assert window.persist()

    return assign_and_save


def is_shown(window, rendered):
    return window.tiles[7] == rendered.rgb565 and window.buttons[7].image == rendered.image


def test_touch_highlights_preview_and_device_then_restores_without_saving(
    window, assign, make_script, wait_until
):
    assign(ScriptAction(str(make_script("pass"))))
    saved, tiles = window.config_path.read_bytes(), window.tiles
    icon = window.icon_catalog.svg(APPEARANCE.icon)
    window.worker.touched.emit(7)
    assert is_shown(window, render_button(APPEARANCE, icon, highlighted=True))
    assert window.worker._tiles == window.tiles
    wait_until(lambda: not window.action_controller.highlighted(7))
    assert window.tiles == tiles
    assert window.buttons[7].image is window.rendered[7].image
    wait_until(lambda: window.action_editor.status.text() == "Erfolgreich beendet")
    assert not window.dirty
    assert window.config_path.read_bytes() == saved


@pytest.mark.parametrize("cause", ["Exit-Code 1", "Programm nicht gefunden: missing-program"])
def test_failure_replaces_content_temporarily_and_keeps_cause_in_sidebar(
    short_error, window, assign, make_script, wait_until, cause
):
    script = ScriptAction(str(make_script("raise SystemExit(1)")))
    assign(script if cause == "Exit-Code 1" else ProgramAction(command="missing-program"))
    saved, tiles = window.config_path.read_bytes(), window.tiles
    window.action_editor.run.click()
    wait_until(lambda: window.action_controller.display_error(7))
    assert is_shown(window, render_button(replace(APPEARANCE, text="Fehler", icon=None)))
    assert window.text_editor.text.toPlainText() == APPEARANCE.text
    wait_until(lambda: not window.action_controller.display_error(7))
    assert window.tiles == tiles
    assert window.action_editor.status.text() == f"Fehler: {cause}"
    assert not window.dirty
    assert window.config_path.read_bytes() == saved


def test_edit_during_feedback_is_kept_afterwards(window, assign, make_script, wait_until):
    assign(ScriptAction(str(make_script("pass"))))
    window.action_controller.touch(7)
    window.set_color(7, "#112233")
    edited = replace(APPEARANCE, background="#112233")
    icon = window.icon_catalog.svg(APPEARANCE.icon)
    assert is_shown(window, render_button(edited, icon, highlighted=True))
    wait_until(lambda: not window.action_controller.highlighted(7))
    assert is_shown(window, render_button(edited, icon))


def test_feedback_does_not_change_transfer_status_of_the_last_edit(window, assign, make_script):
    assign(ScriptAction(str(make_script("pass"))))
    edited = window.revision
    window.synchronized(edited)
    assert "bestätigt" in window.transfer.text()
    window.action_controller.touch(7)
    assert window.revision > edited
    assert "bestätigt" in window.transfer.text()
    window.set_color(7, "#112233")
    window.synchronized(window.revision - 1)
    assert "ausstehend" in window.transfer.text()
    window.action_controller.touch(7)
    window.synchronized(window.revision)
    assert "bestätigt" in window.transfer.text()


def test_vibration_setting_is_applied_and_survives_restart(window, assign, make_script, app):
    assign(ScriptAction(str(make_script("pass"))))
    assert window.vibration.isChecked()
    window.action_controller.touch(7)
    assert window.worker._take_vibration_request()
    window.vibration.click()
    window.action_controller.touch(7)
    assert not window.worker._take_vibration_request()
    window.close()
    assert load_config(window.config_path).vibration is False
    restored = MainWindow(window.config_path, load_config(window.config_path))
    try:
        assert not restored.vibration.isChecked()
        restored.action_controller.touch(7)
        assert not restored.worker._take_vibration_request()
    finally:
        restored.close()
        app.processEvents()


def test_touches_from_the_device_thread_run_each_action_once(
    connect_to, app, tmp_path, make_script, wait_until
):
    connected, vibrated = threading.Event(), threading.Event()
    log = tmp_path / "log"

    class Device(FakeDevice):
        def poll(self):
            if not connected.is_set():
                connected.set()
                # The script of button 0 is still running at its second touch.
                self.touches += [
                    TouchEvent(key, pressed) for key in (0, 0, 4) for pressed in (True, False)
                ]
            threading.Event().wait(0.01)

        def vibrate(self):
            vibrated.set()

    connect_to(Device)
    script = make_script(f"import time; open({str(log)!r}, 'a').write('x'); time.sleep(0.5)")
    actions = (ScriptAction(str(script)), *DEFAULT_ACTIONS[1:])
    window = MainWindow(tmp_path / "config.json", Configuration(DEFAULT_BUTTONS, actions))
    try:
        wait_until(lambda: window.action_controller.status(0) == "Erfolgreich beendet")
        assert log.read_text() == "x"
        assert vibrated.is_set()
        assert window.action_controller.status(4) == ""
    finally:
        window.close()
        app.processEvents()
