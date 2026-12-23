"""Script output in the sidebar, the preview, and the tiles sent to the device."""

import json
import shlex
from dataclasses import replace

import pytest
from fake_device import FakeDevice
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QScrollArea

from openloupe import protocol
from openloupe.actions import NoAction, OutputAction, ProgramAction, ScriptAction
from openloupe.config import (
    DEFAULT_ACTIONS,
    DEFAULT_BUTTONS,
    ButtonAppearance,
    Configuration,
    load_config,
)
from openloupe.gui import MainWindow
from openloupe.rendering import render_button

APPEARANCE = ButtonAppearance("#C0E0FF", "Fest", "phosphor:house", None, "above")


@pytest.fixture
def output_of(make_script):
    """Create an output action whose script prints the given text."""

    def create(text, interval=3600):
        return OutputAction(str(make_script(f"print({text!r})", "output.py")), "", interval)

    return create


@pytest.fixture
def reopen(app, window):
    """Close the window and open another one with the saved configuration."""
    reopened = []

    def close_and_open():
        (reopened or [window])[-1].close()
        reopened.append(MainWindow(window.config_path, load_config(window.config_path)))
        return reopened[-1]

    yield close_and_open
    for widget in reopened:
        widget.close()
    app.processEvents()


def choose_type(window, name):
    selector = window.action_editor.type
    selector.setCurrentIndex(selector.findData(name))


def assert_shows(window, index, appearance):
    icon = window.icon_catalog.svg(appearance.icon)
    expected = render_button(appearance, icon)
    assert window.tiles[index] == expected.rgb565
    assert window.buttons[index].image == expected.image


def shown_text(window, index=0):
    return window.action_controller.displayed_appearance(index, APPEARANCE).text


def test_sidebar_shows_only_what_applies_to_each_action(window):
    editor = window.action_editor
    groups = {
        "command": editor.program_fields,
        "script": editor.script_fields,
        "interval": editor.interval_fields,
        "text": window.text_editor.text_fields,
        "icon": window.icon_editor,
    }
    expected = {
        "none": {"text", "icon"},
        "program": {"command", "text", "icon"},
        "script": {"script", "text", "icon"},
        "output": {"script", "interval"},
    }
    window.select_key(3)
    for name in ("program", "script", "output", "none", "output"):
        choose_type(window, name)
        assert {key for key, group in groups.items() if not group.isHidden()} == expected[name]
        assert not window.text_editor.automatic.isHidden()
    assert "Skript auswählen" in editor.status.text()
    assert not editor.run.isEnabled()
    assert window.actions == DEFAULT_ACTIONS[:3] + (OutputAction(),) + DEFAULT_ACTIONS[4:]
    window.select_key(4)
    assert not window.icon_editor.isHidden()
    window.select_key(3)
    assert window.icon_editor.isHidden()


def test_sidebar_fits_its_content_for_every_action(window, app):
    window.show()
    scroll = window.sidebar.findChild(QScrollArea)
    for name in ("none", "program", "script", "output"):
        choose_type(window, name)
        app.processEvents()
        assert scroll.widget().width() <= scroll.viewport().width()


def test_click_on_the_preview_runs_nothing(window, make_script, tmp_path):
    log = tmp_path / "log"
    script = make_script(f"open({str(log)!r}, 'a').write('x')")
    window.set_action(0, ScriptAction(str(script)))
    window.set_action(1, ProgramAction(command=shlex.quote(str(script))))
    for index in (1, 0, 2):
        window.buttons[index].click()
    QTest.qWait(300)
    assert not log.exists()


def test_open_icon_dialog_closes_when_output_replaces_the_icon(window, output_of):
    window.icon_editor.open_picker()
    window.set_action(0, output_of("x"))
    assert window.icon_editor.dialog is None


def test_interval_is_limited_and_published_only_when_finished(window, app, output_of):
    window.set_action(0, output_of("x"))
    field = window.action_editor.interval
    assert (field.minimum(), field.maximum(), field.value()) == (1, 86400, 3600)
    field.selectAll()
    QTest.keyClicks(field, "60")
    assert window.actions[0].interval == 3600
    QTest.keyClick(field, Qt.Key.Key_Return)
    assert window.actions[0].interval == 60
    field.stepUp()
    assert window.actions[0].interval == 61
    field.selectAll()
    QTest.keyClicks(field, "999999")
    window.select_key(1)
    assert 1 <= window.actions[0].interval <= 86400
    window.select_key(0)
    field.selectAll()
    QTest.keyClicks(field, "7")
    window.select_key(1)  # Commits what is still being typed for the previous button.
    assert window.actions[0].interval == 7
    assert window.actions[1] == NoAction()


def test_wheel_over_the_interval_keeps_it(window, app, output_of):
    window.set_action(0, output_of("x"))
    field = window.action_editor.interval
    event = QWheelEvent(
        QPointF(5, 5),
        field.mapToGlobal(QPointF(5, 5)),
        QPoint(),
        QPoint(0, 120),
        Qt.MouseButton.NoButton,
        Qt.KeyboardModifier.NoModifier,
        Qt.ScrollPhase.NoScrollPhase,
        False,
    )
    app.sendEvent(field, event)
    assert window.actions[0].interval == 3600


def test_plain_output_looks_like_fixed_text_and_is_never_saved(window, output_of, wait_until):
    window.set_button(0, APPEARANCE)
    window.set_action(0, output_of("CPU\n42 %"))
    assert_shows(window, 0, replace(APPEARANCE, text="", icon=None))
    assert window.persist()
    saved = window.config_path.read_bytes()
    wait_until(lambda: shown_text(window) == "CPU\n42 %")
    assert_shows(window, 0, replace(APPEARANCE, text="CPU\n42 %", icon=None))
    assert window.worker._tiles == window.tiles
    assert not window.dirty
    assert window.config_path.read_bytes() == saved


def test_color_edit_changes_the_display_without_another_run(
    window, make_script, tmp_path, wait_until
):
    log = tmp_path / "log"
    script = make_script(f"open({str(log)!r}, 'a').write('x'); print('42')")
    window.set_action(0, OutputAction(str(script), "", 3600))
    wait_until(lambda: shown_text(window) == "42")
    window.set_color(0, "#FFFFFF")
    assert_shows(window, 0, ButtonAppearance("#FFFFFF", "42"))
    window.text_editor.automatic.setChecked(False)
    window.text_editor.foreground_edited.emit(0, "#FF0000")
    assert_shows(window, 0, ButtonAppearance("#FFFFFF", "42", foreground="#FF0000"))
    QTest.qWait(200)
    assert log.read_text() == "x"


def test_icon_and_text_return_unchanged_after_restart(window, reopen, output_of, wait_until):
    window.set_button(0, APPEARANCE)
    window.set_action(0, output_of("Wert"))
    restarted = reopen()
    assert restarted.buttons_config[0] == APPEARANCE
    assert_shows(restarted, 0, replace(APPEARANCE, text="", icon=None))
    assert restarted.icon_editor.isHidden()
    wait_until(lambda: shown_text(restarted) == "Wert")
    choose_type(restarted, "none")
    assert_shows(restarted, 0, APPEARANCE)
    assert restarted.text_editor.text.toPlainText() == "Fest"
    assert not restarted.icon_editor.isHidden()


def test_actions_of_all_types_survive_a_restart(window, reopen):
    actions = (
        ProgramAction(command='editor "zwei Worte"'),
        ScriptAction("/opt/a.sh", "--quick"),
        OutputAction("/opt/b.sh", "--kurz 'zwei Worte'", 86400),
    )
    for index, action in enumerate(actions):
        window.set_action(index, action)
    restarted = reopen()
    assert restarted.actions == actions + DEFAULT_ACTIONS[3:]
    restarted.select_key(2)
    editor = restarted.action_editor
    assert editor.path.text() == "/opt/b.sh"
    assert editor.arguments.text() == "--kurz 'zwei Worte'"
    assert editor.interval.value() == 86400


def test_run_now_reports_success_warning_overflow_and_failure(
    window, make_script, output_of, wait_until
):
    window.set_action(0, output_of("kurz"))
    status = window.action_editor.status
    wait_until(lambda: status.text().startswith("Aktualisiert um"))
    output_of(json.dumps({"text": "lang " * 200, "foreground": 1}))
    window.action_editor.run.click()
    assert status.text().startswith("Läuft …")
    wait_until(lambda: "„foreground“" in status.text())
    assert "unvollständig" in status.text()
    assert window.text_editor.overflow.isHidden()  # Refers to the saved text only.
    make_script("raise SystemExit(4)", "output.py")
    window.action_editor.run.click()
    wait_until(lambda: status.text() == "Fehler: Exit-Code 4")
    assert_shows(window, 0, ButtonAppearance(text="Fehler"))


def test_refresh_keeps_input_in_progress_and_its_error(window, output_of, wait_until):
    window.set_action(0, output_of("eins"))
    wait_until(lambda: shown_text(window) == "eins")
    editor = window.action_editor
    editor.arguments.setText("halb getippt")
    output_of("zwei")
    window.action_controller.execute(0)
    wait_until(lambda: shown_text(window) == "zwei")
    assert editor.arguments.text() == "halb getippt"
    editor.path.setText("relativ.sh")
    assert not editor.commit()
    output_of("drei")
    window.action_controller.execute(0)
    wait_until(lambda: shown_text(window) == "drei")
    assert "absolut" in editor.status.text()


def test_close_ends_output_script_with_children_but_not_other_scripts(
    window, process_family, make_script, tmp_path, wait_until
):
    gate, log = tmp_path / "gate", tmp_path / "log"
    other = make_script(
        "import os, sys, time\n"
        "while not os.path.exists(sys.argv[1]): time.sleep(0.01)\n"
        "open(sys.argv[2], 'a').write('x')",
        "other.py",
    )
    arguments = shlex.join([str(gate), str(log)])
    window.set_action(0, OutputAction(process_family.path))
    window.set_action(1, ScriptAction(str(other), arguments))
    window.set_action(2, ProgramAction(command=f"{shlex.quote(str(other))} {arguments}"))
    window.action_controller.execute(1)
    window.action_controller.execute(2)
    wait_until(process_family.is_running)
    window.close()
    wait_until(process_family.has_ended)
    gate.touch()
    wait_until(lambda: log.exists() and log.read_text() == "xx")


def test_device_receives_the_current_output_when_it_connects(
    app, tmp_path, monkeypatch, connect_to, output_of, wait_until
):
    monkeypatch.setattr(protocol, "discover", lambda: [])
    drawn = []

    class Device(FakeDevice):
        def draw(self, tiles, previous):
            drawn.append(tiles)

        def poll(self):
            QTest.qSleep(10)

    actions = (output_of("offline"), *DEFAULT_ACTIONS[1:])
    window = MainWindow(tmp_path / "device.json", Configuration(DEFAULT_BUTTONS, actions))
    try:
        wait_until(lambda: shown_text(window) == "offline")
        assert_shows(window, 0, ButtonAppearance(text="offline"))
        assert drawn == []
        connect_to(Device)
        wait_until(lambda: drawn)
        assert drawn[0] == window.tiles
    finally:
        window.close()
        app.processEvents()
