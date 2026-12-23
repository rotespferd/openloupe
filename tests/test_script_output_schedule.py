"""Schedule, displayed state, and status of buttons that show script output."""

import json
import shlex

import pytest
from PySide6.QtTest import QTest

from openloupe import output_process
from openloupe.action_controller import ActionController
from openloupe.actions import NoAction, OutputAction, ScriptAction
from openloupe.config import DEFAULT_ACTIONS, ButtonAppearance

CONFIGURED = ButtonAppearance("#102030", "Fest", "phosphor:house", "#ABCDEF", "above")
EMPTY = ButtonAppearance("#102030", "", None, "#ABCDEF", "above")
LONG_INTERVAL = 3600

# Logs start and end, so that overlapping instances would show up as "((".
LOG_RUN = """
import sys, time
log, duration = sys.argv[1], float(sys.argv[2])
with open(log, "a", buffering=1) as stream:
    stream.write("(")
    time.sleep(duration)
    stream.write(")")
print(open(log).read().count(")"))
"""


@pytest.fixture
def controller(app):
    controller = ActionController(DEFAULT_ACTIONS, vibration=True)
    yield controller
    controller.shutdown()


@pytest.fixture
def display_changes(controller):
    changes = []
    controller.display_changed.connect(changes.append)
    return changes


@pytest.fixture
def source(tmp_path, make_script):
    """An output action that prints whatever was last written with source.set()."""

    class Source:
        path = tmp_path / "content"
        action = OutputAction(
            str(make_script("import sys; print(open(sys.argv[1]).read())", "source.py")),
            shlex.quote(str(path)),
            LONG_INTERVAL,
        )

        def set(self, content):
            text = content if isinstance(content, str) else json.dumps(content)
            self.path.write_text(text, encoding="utf-8")

    return Source()


def shown(controller, index=0):
    return controller.displayed_appearance(index, CONFIGURED)


def tick(controller, index=0):
    """Let the refresh interval elapse now."""
    controller._refresh_timers[index].timeout.emit()


def test_only_the_background_is_shown_until_the_first_result(controller, source, wait_until):
    assert shown(controller) == CONFIGURED
    controller.set_action(0, OutputAction())
    assert shown(controller) == EMPTY
    assert controller.status(0) == ""
    source.set("42 %")
    controller.set_action(0, source.action)
    assert shown(controller) == EMPTY
    assert controller.status(0) == "Läuft …"
    wait_until(lambda: shown(controller).text == "42 %")
    assert controller.status(0).startswith("Aktualisiert um ")
    controller.set_action(0, NoAction())
    assert shown(controller) == CONFIGURED


def test_start_runs_assigned_output_scripts_at_once(app, make_script, tmp_path, wait_until):
    log = tmp_path / "log"
    script = ScriptAction(str(make_script(f"open({str(log)!r}, 'w')")))
    output = OutputAction(str(make_script("print('da')", "output.py")), "", LONG_INTERVAL)
    controller = ActionController((script, output, *DEFAULT_ACTIONS[2:]), vibration=True)
    controller.start()
    wait_until(lambda: shown(controller, 1).text == "da")
    assert not log.exists()
    controller.shutdown()


def test_script_colors_apply_until_a_result_omits_them(controller, source, wait_until):
    source.set({"text": "93 %", "background": "#c00000"})
    controller.set_action(0, source.action)
    wait_until(
        lambda: shown(controller) == ButtonAppearance("#C00000", "93 %", None, "#ABCDEF", "above")
    )
    automatic = ButtonAppearance("#102030")
    assert controller.displayed_appearance(0, automatic) == ButtonAppearance("#C00000", "93 %")
    source.set({"foreground": "#00FF00"})
    tick(controller)
    wait_until(
        lambda: shown(controller) == ButtonAppearance("#102030", "", None, "#00FF00", "above")
    )
    source.set("50 %")
    tick(controller)
    wait_until(
        lambda: shown(controller) == ButtonAppearance("#102030", "50 %", None, "#ABCDEF", "above")
    )


def test_invalid_values_are_named_in_the_status(controller, source, wait_until):
    source.set({"text": "ok", "background": "rot"})
    controller.set_action(0, source.action)
    wait_until(lambda: shown(controller).text == "ok")
    assert "„background“ ist keine Farbe" in controller.status(0)


def test_unchanged_output_is_not_rendered_again(controller, source, display_changes, wait_until):
    source.set("gleich")
    controller.set_action(0, source.action)
    wait_until(lambda: shown(controller).text == "gleich")
    display_changes.clear()
    controller.execute(0)
    wait_until(lambda: controller.status(0) != "Läuft …")
    assert display_changes == []


def test_interval_repeats_and_never_overlaps(controller, make_script, tmp_path, wait_until):
    log = tmp_path / "log"
    arguments = f"{shlex.quote(str(log))} 1.3"
    controller.set_action(0, OutputAction(str(make_script(LOG_RUN)), arguments, 1))
    wait_until(lambda: shown(controller).text == "3")
    controller.shutdown()
    assert "((" not in log.read_text()


def test_touch_updates_at_once_restarts_the_interval_and_never_overlaps(
    controller, make_script, tmp_path, wait_until
):
    log = tmp_path / "log"
    action = OutputAction(str(make_script(LOG_RUN)), f"{shlex.quote(str(log))} 0.3", LONG_INTERVAL)
    controller.set_action(0, action)
    wait_until(lambda: shown(controller).text == "1")
    timer = controller._refresh_timers[0]
    assert timer.remainingTime() < LONG_INTERVAL * 1000
    timer.start(5000)
    controller.touch(0)
    assert controller.highlighted(0)
    assert timer.remainingTime() > 5000
    controller.touch(0)
    tick(controller)
    wait_until(lambda: shown(controller).text == "2")
    QTest.qWait(500)
    assert log.read_text() == "()()"


@pytest.mark.parametrize(
    ("body", "cause"),
    [
        ("raise SystemExit('kaputt')", "Exit-Code 1: kaputt"),
        (None, "Skriptdatei nicht gefunden"),
        ("import time; time.sleep(20)", "Zeitüberschreitung nach 1 Sekunden"),
    ],
)
def test_failure_replaces_the_value_until_a_run_succeeds(
    controller, make_script, monkeypatch, wait_until, body, cause
):
    monkeypatch.setattr(output_process, "TIMEOUT_S", 1)
    script = make_script('print(\'{"text": "1", "background": "#FFFFFF"}\')')
    controller.set_action(0, OutputAction(str(script), "", LONG_INTERVAL))
    wait_until(lambda: shown(controller).text == "1")
    if body is None:
        script.unlink()
    else:
        make_script(body)
    tick(controller)
    wait_until(lambda: shown(controller).text == "Fehler")
    assert shown(controller).background == CONFIGURED.background
    assert controller.status(0).startswith(f"Fehler: {cause}")
    assert not controller.display_error(0)  # Lasts until the next success, not 3 seconds.
    make_script("print(2)")
    wait_until(lambda: not controller._runner.is_running(0))
    tick(controller)
    wait_until(lambda: shown(controller).text == "2")


def test_changed_action_ends_the_running_script_and_drops_its_output(
    controller, source, process_family, wait_until
):
    source.set("alt")
    controller.set_action(0, source.action)
    wait_until(lambda: shown(controller).text == "alt")
    controller.set_action(0, OutputAction(process_family.path))
    assert shown(controller) == EMPTY
    wait_until(process_family.is_running)
    controller.set_action(0, source.action)
    wait_until(process_family.has_ended)
    wait_until(lambda: shown(controller).text == "alt")


def test_hanging_script_does_not_block_other_buttons(
    controller, process_family, make_script, wait_until
):
    controller.set_action(0, OutputAction(process_family.path))
    wait_until(process_family.is_running)
    controller.set_action(1, ScriptAction(str(make_script("pass"))))
    controller.touch(1)
    wait_until(lambda: controller.status(1) == "Erfolgreich beendet", timeout=3)
    assert controller.status(0) == "Läuft …"


def test_shutdown_ends_the_schedule(controller, source, display_changes, wait_until):
    source.set("x")
    controller.set_action(0, OutputAction(source.action.path, source.action.arguments, 1))
    wait_until(lambda: shown(controller).text == "x")
    controller.shutdown()
    display_changes.clear()
    source.set("y")
    QTest.qWait(1300)
    assert display_changes == []
