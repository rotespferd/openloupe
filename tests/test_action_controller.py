import shlex
from types import SimpleNamespace

import pytest
from PySide6.QtTest import QTest

from openloupe import action_controller
from openloupe.action_controller import ActionController
from openloupe.actions import ProgramAction, ScriptAction
from openloupe.config import DEFAULT_ACTIONS

APPEND_AND_WAIT_FOR_GATE = """
import os, sys, time
gate, log = sys.argv[1:]
open(log, "a").write("x")
deadline = time.monotonic() + 20
while not os.path.exists(gate) and time.monotonic() < deadline:
    time.sleep(0.01)
"""


@pytest.fixture
def controller(app):
    controller = ActionController(DEFAULT_ACTIONS, vibration=True)
    yield controller
    controller.shutdown()


@pytest.fixture
def feedback(controller):
    """Record what a touch causes as (highlighted, error) per change, and vibrations."""

    recorded = SimpleNamespace(display=[], vibrations=0)

    def display_changed(index):
        recorded.display.append(
            (index, controller.highlighted(index), controller.display_error(index))
        )

    def vibrate():
        recorded.vibrations += 1

    controller.display_changed.connect(display_changed)
    controller.vibration_requested.connect(vibrate)
    return recorded


@pytest.fixture
def gated_script(make_script, tmp_path):
    """A script that logs its start and runs until the gate file exists."""
    script, gate, log = make_script(APPEND_AND_WAIT_FOR_GATE), tmp_path / "gate", tmp_path / "log"
    yield ScriptAction(str(script), shlex.join([str(gate), str(log)])), gate, log
    gate.touch()


@pytest.mark.parametrize("action", [None, ProgramAction(), ProgramAction(command=" ")])
def test_touch_without_startable_action_does_nothing(controller, feedback, action):
    if action is not None:
        controller.set_action(2, action)
    controller.touch(2)
    assert feedback.display == []
    assert feedback.vibrations == 0
    assert controller.status(2) == ""


def test_touch_highlights_briefly_and_vibrates(controller, feedback, make_script, wait_until):
    controller.set_action(2, ScriptAction(str(make_script("pass"))))
    controller.touch(2)
    assert feedback.display == [(2, True, False)]
    assert feedback.vibrations == 1
    wait_until(lambda: not controller.highlighted(2))
    assert feedback.display == [(2, True, False), (2, False, False)]
    wait_until(lambda: controller.status(2) == "Erfolgreich beendet")


def test_disabled_vibration_only_highlights(controller, feedback, make_script):
    controller.vibration = False
    controller.set_action(2, ScriptAction(str(make_script("pass"))))
    controller.touch(2)
    assert controller.highlighted(2)
    assert feedback.vibrations == 0


def test_execute_gives_no_touch_feedback(controller, feedback, make_script, wait_until):
    controller.set_action(2, ScriptAction(str(make_script("pass"))))
    controller.execute(2)
    wait_until(lambda: controller.status(2) == "Erfolgreich beendet")
    assert feedback.display == []
    assert feedback.vibrations == 0


def test_running_script_is_not_started_again_but_touch_is_confirmed(
    controller, feedback, gated_script, make_script, wait_until
):
    script, gate, log = gated_script
    controller.set_action(0, script)
    controller.set_action(1, ScriptAction(str(make_script("pass", "other.py"))))
    controller.touch(0)
    wait_until(log.exists)
    controller.touch(0)
    controller.touch(1)
    assert feedback.vibrations == 3
    wait_until(lambda: controller.status(1) == "Erfolgreich beendet")
    assert controller.status(0) == "Läuft …"
    assert log.read_text() == "x"
    gate.touch()
    wait_until(lambda: controller.status(0) == "Erfolgreich beendet")
    controller.touch(0)
    wait_until(lambda: log.read_text() == "xx")


@pytest.mark.parametrize(
    ("body", "cause"),
    [("raise SystemExit(1)", "Fehler: Exit-Code 1"), (None, "Fehler: Programm nicht gefunden")],
)
def test_failure_is_shown_temporarily_and_its_cause_remains(
    app, monkeypatch, make_script, wait_until, body, cause
):
    monkeypatch.setattr(action_controller, "ERROR_MS", 100)
    controller = ActionController(DEFAULT_ACTIONS, vibration=True)
    controller.set_action(
        4,
        ScriptAction(str(make_script(body)))
        if body
        else ProgramAction(command="openloupe-missing-program"),
    )
    controller.touch(4)
    wait_until(lambda: controller.display_error(4))
    assert controller.status(4).startswith(cause)
    wait_until(lambda: not controller.display_error(4))
    assert controller.status(4).startswith(cause)
    controller.shutdown()


def test_success_and_changed_action_remove_the_error_immediately(
    controller, make_script, wait_until
):
    action = ScriptAction(str(make_script("raise SystemExit(1)")))
    controller.set_action(0, action)
    controller.execute(0)
    wait_until(lambda: controller.display_error(0))
    make_script("pass")
    controller.execute(0)
    wait_until(lambda: not controller.display_error(0), timeout=2)
    assert controller.status(0) == "Erfolgreich beendet"
    make_script("raise SystemExit(1)")
    controller.execute(0)
    wait_until(lambda: controller.display_error(0))
    controller.set_action(0, ProgramAction(command="other"))
    assert not controller.display_error(0)
    assert controller.status(0) == ""


def test_shutdown_ends_feedback_and_ignores_late_touches(controller, feedback, gated_script):
    script, _, log = gated_script
    controller.set_action(0, ProgramAction(command="openloupe-missing-program"))
    controller.touch(0)
    controller.set_action(1, script)
    controller.shutdown()
    recorded = list(feedback.display)
    controller.touch(1)
    QTest.qWait(300)
    assert feedback.display == recorded
    assert not log.exists()
