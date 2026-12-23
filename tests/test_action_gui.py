import json
import shlex
from dataclasses import asdict, replace

import pytest
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest

from openloupe import protocol
from openloupe.actions import NoAction, ProgramAction, ScriptAction
from openloupe.config import DEFAULT_ACTIONS, DEFAULT_BUTTONS, load_config
from openloupe.gui import MainWindow


def choose_type(window, name):
    selector = window.action_editor.type
    selector.setCurrentIndex(selector.findData(name))


def visible_fields(editor):
    return [not group.isHidden() for group in (editor.program_fields, editor.script_fields)]


def test_action_change_affects_only_selected_button_and_keeps_appearance(window, monkeypatch):
    appearance = replace(DEFAULT_BUTTONS[8], text="Bleibt", icon="phosphor:house")
    window.set_button(8, appearance)
    window.select_key(8)
    revision, tiles = window.revision, window.tiles
    monkeypatch.setattr(window.worker, "set_tiles", lambda *args: pytest.fail("No transfer"))
    editor = window.action_editor
    assert visible_fields(editor) == [False, False]
    choose_type(window, "program")
    assert visible_fields(editor) == [True, False]
    choose_type(window, "script")
    assert visible_fields(editor) == [False, True]
    assert window.actions == DEFAULT_ACTIONS[:8] + (ScriptAction(),) + DEFAULT_ACTIONS[9:]
    assert window.buttons_config[8] == appearance
    assert (window.revision, window.tiles) == (revision, tiles)
    assert window.dirty
    window.select_key(0)
    assert visible_fields(editor) == [False, False]


def test_typing_is_published_only_when_finished_and_saved_across_restart(window, app):
    window.select_key(3)
    choose_type(window, "program")
    editor = window.action_editor
    QTest.keyClicks(editor.command, 'editor "zwei Worte"')
    assert window.actions[3] == ProgramAction()
    QTest.keyClick(editor.command, Qt.Key.Key_Return)
    assert window.actions[3] == ProgramAction(command='editor "zwei Worte"')
    QTest.qWait(250)
    assert not window.dirty
    restored = MainWindow(window.config_path, load_config(window.config_path))
    try:
        assert restored.actions == window.actions
        restored.select_key(3)
        assert restored.action_editor.command.text() == 'editor "zwei Worte"'
    finally:
        restored.close()
        app.processEvents()


def test_selection_change_and_close_commit_input_for_the_edited_button(window):
    choose_type(window, "program")
    QTest.keyClicks(window.action_editor.command, "first")
    window.buttons[4].click()
    assert window.actions[0] == ProgramAction(command="first")
    assert window.actions[4] == NoAction()
    choose_type(window, "script")
    QTest.keyClicks(window.action_editor.path, "/opt/skript.sh")
    QTest.keyClicks(window.action_editor.arguments, "--quick")
    window.close()
    actions = load_config(window.config_path).actions
    assert actions[0] == ProgramAction(command="first")
    assert actions[4] == ScriptAction("/opt/skript.sh", "--quick")


def test_script_path_expands_home_and_rejects_relative_path(window, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path))
    choose_type(window, "script")
    editor = window.action_editor
    editor.path.setText("~/skript.sh")
    assert editor.commit()
    expected = ScriptAction(str(tmp_path / "skript.sh"))
    assert window.actions[0] == expected
    assert editor.path.text() == expected.path
    editor.path.setText("skript.sh")
    run_requests = []
    editor.run_requested.connect(run_requests.append)
    editor.run.click()
    assert run_requests == []
    assert window.actions[0] == expected
    assert "absolut" in editor.status.text()
    editor.path.setText(expected.path)
    assert editor.commit()
    assert editor.status.text() == ""


def test_run_is_offered_only_with_a_target_and_hints_at_missing_input(window):
    editor = window.action_editor
    assert not editor.run.isEnabled()
    assert editor.status.text() == ""
    for name, field, hint in (
        ("program", editor.command, "Befehl"),
        ("script", editor.path, "Skript"),
    ):
        choose_type(window, name)
        assert not editor.run.isEnabled()
        assert hint in editor.status.text()
        field.setText("/x")
        assert editor.run.isEnabled()


def test_run_commits_pending_input_and_reports_success_and_failure(
    window, make_script, tmp_path, wait_until
):
    script, target = make_script("import sys; open(sys.argv[1], 'w')"), tmp_path / "target"
    editor = window.action_editor
    choose_type(window, "script")
    editor.path.setText(str(script))
    editor.arguments.setText(shlex.quote(str(target)))
    editor.run.click()
    assert editor.status.text() == "Läuft …"
    wait_until(lambda: editor.status.text() == "Erfolgreich beendet")
    assert target.exists()
    editor.path.setText("/missing/skript.sh")
    editor.run.click()
    wait_until(lambda: "Skriptdatei nicht gefunden: /missing/skript.sh" in editor.status.text())
    choose_type(window, "program")
    editor.command.setText("openloupe-missing-program")
    editor.run.click()
    wait_until(lambda: "Programm nicht gefunden" in editor.status.text())


def test_result_stays_with_its_button_and_keeps_input_in_progress(window, make_script, wait_until):
    window.set_action(0, ScriptAction(str(make_script("raise SystemExit(3)"))))
    window.action_controller.execute(0)
    window.select_key(1)
    choose_type(window, "program")
    window.action_editor.command.setText("half typed")
    wait_until(lambda: window.action_controller.status(0) == "Fehler: Exit-Code 3")
    assert window.action_editor.command.text() == "half typed"
    assert "Exit-Code" not in window.action_editor.status.text()
    window.select_key(0)
    assert window.action_editor.status.text() == "Fehler: Exit-Code 3"
    window.action_editor.arguments.setText("--changed")
    window.action_editor.commit()
    assert window.action_editor.status.text() == ""


def test_changed_action_discards_result_of_running_script(window, make_script, app):
    window.set_action(0, ScriptAction(str(make_script("import time; time.sleep(0.2)"))))
    window.action_controller.execute(0)
    window.set_action(0, ScriptAction(str(make_script("import time; time.sleep(0.2)", "b.py"))))
    window.action_controller.execute(0)
    assert window.action_controller.status(0) == "Läuft …"  # Not blocked by the old script.
    window.set_action(0, ProgramAction(command="other"))
    QTest.qWait(400)
    assert window.action_controller.status(0) == ""


def test_file_dialog_assigns_script_and_cancel_keeps_assignment(window, make_script):
    script = make_script("pass", "mein skript.py")
    choose_type(window, "script")
    editor = window.action_editor
    editor.arguments.setText("--quick")
    editor.choose.click()
    editor.dialog.selectFile(str(script))
    editor.dialog.accept()
    assert window.actions[0] == ScriptAction(str(script), "--quick")
    assert editor.dialog is None
    editor.choose.click()
    editor.dialog.reject()
    assert editor.dialog is None
    editor.choose.click()
    window.select_key(1)
    assert editor.dialog is None
    assert window.actions[0] == ScriptAction(str(script), "--quick")
    assert window.actions[1] == NoAction()


def test_wheel_over_type_selector_keeps_action(window, app):
    window.set_action(0, ProgramAction(command="keep"))
    selector = window.action_editor.type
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
    assert window.actions[0] == ProgramAction(command="keep")


def test_stored_application_survives_visiting_its_button(window, wait_until):
    window.set_action(0, ProgramAction(app="org.example.App"))
    editor = window.action_editor
    editor.run.click()
    wait_until(lambda: "Anwendung nicht verfügbar" in editor.status.text())
    window.select_key(1)
    assert window.actions[0] == ProgramAction(app="org.example.App")


def test_v2_file_is_unchanged_until_an_action_is_assigned(app, tmp_path, monkeypatch):
    monkeypatch.setattr(protocol, "discover", lambda: [])
    path = tmp_path / "v2.json"
    buttons = [asdict(replace(DEFAULT_BUTTONS[0], text=str(index))) for index in range(15)]
    path.write_text(json.dumps({"version": 2, "device": "loupedeck-live-s", "buttons": buttons}))
    original = path.read_bytes()
    widget = MainWindow(path, load_config(path))
    widget.select_key(5)
    widget.close()
    assert path.read_bytes() == original

    widget = MainWindow(path, load_config(path))
    widget.set_action(2, ProgramAction(command="true"))
    widget.close()
    data = json.loads(path.read_text())
    assert data["version"] == 3
    assert [button["text"] for button in data["buttons"]] == [str(index) for index in range(15)]
    assert load_config(path).actions[2] == ProgramAction(command="true")
    app.processEvents()
