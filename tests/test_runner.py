import json
import shlex

import pytest

from openloupe.actions import NoAction, ProgramAction, ScriptAction
from openloupe.runner import ActionResult, ActionRunner

WRITE_ARGUMENTS = """
import json, os, sys
target = sys.argv[1]
with open(target + ".tmp", "w") as stream:
    json.dump({"arguments": sys.argv[2:], "cwd": os.getcwd()}, stream)
os.replace(target + ".tmp", target)
"""

WAIT_FOR_GATE = """
import os, sys, time
gate, target = sys.argv[1:]
deadline = time.monotonic() + 20
while not os.path.exists(gate) and time.monotonic() < deadline:
    time.sleep(0.01)
print("output after OpenLoupe is gone", flush=True)
open(target, "a").write("x")
"""


@pytest.fixture
def runner(app):
    runner = ActionRunner()
    yield runner
    runner.shutdown()


@pytest.fixture
def results(runner):
    received = []
    runner.finished.connect(lambda *result: received.append(result))
    return received


@pytest.fixture
def run(runner, results, wait_until):
    """Run one action on button 0 and return its result."""

    def run_and_wait(action):
        results.clear()
        assert runner.run(0, action)
        assert results == []  # Results always arrive after run() has returned.
        wait_until(lambda: results)
        index, executed, result = results[0]
        assert (index, executed) == (0, action)
        return result

    return run_and_wait


def test_command_keeps_quoted_argument_and_does_not_use_a_shell(
    run, make_script, tmp_path, home, wait_until
):
    script, target = make_script(WRITE_ARGUMENTS), tmp_path / "result.json"
    command = f'{shlex.quote(str(script))} {shlex.quote(str(target))} "zwei Worte" && x'
    assert run(ProgramAction(command=command)).ok
    wait_until(target.exists)
    assert json.loads(target.read_text()) == {
        "arguments": ["zwei Worte", "&&", "x"],
        "cwd": str(home.resolve()),
    }


def test_script_receives_arguments_and_uses_current_file_content(run, make_script, tmp_path):
    script, target = make_script(WRITE_ARGUMENTS, "mein skript.py"), tmp_path / "result.json"
    action = ScriptAction(str(script), f"{shlex.quote(str(target))} --name 'Grüße Welt'")
    assert run(action) == ActionResult(True, "Erfolgreich beendet")
    assert json.loads(target.read_text())["arguments"] == ["--name", "Grüße Welt"]
    make_script("raise SystemExit(7)", "mein skript.py")
    assert run(action) == ActionResult(False, "Exit-Code 7")


def test_script_ended_by_signal_names_the_signal(run, make_script):
    script = make_script("import os; os.kill(os.getpid(), 9)")
    assert run(ScriptAction(str(script))) == ActionResult(False, "Durch Signal 9 beendet")


def missing_file(path):
    pass


def directory(path):
    path.mkdir()


def not_executable(path):
    path.write_text("#!/bin/sh\n")
    path.chmod(0o644)


def without_shebang(path):
    path.write_text("echo hello\n")
    path.chmod(0o755)


def without_interpreter(path):
    path.write_text("#!/missing/interpreter\n")
    path.chmod(0o755)


@pytest.mark.parametrize(
    "prepare,message",
    [
        (missing_file, "Skriptdatei nicht gefunden"),
        (directory, "Skriptdatei nicht gefunden"),
        (not_executable, "Skript ist nicht ausführbar"),
        (without_shebang, "Skript hat keine gültige Shebang-Zeile"),
        (without_interpreter, "Interpreter der Shebang-Zeile nicht gefunden"),
    ],
)
def test_script_start_failures_name_cause_and_path(run, tmp_path, prepare, message):
    path = tmp_path / "skript"
    prepare(path)
    assert run(ScriptAction(str(path))) == ActionResult(False, f"{message}: {path}")


@pytest.mark.parametrize(
    "prepare,message",
    [
        (missing_file, "Programm nicht gefunden"),
        (not_executable, "Programm ist nicht ausführbar"),
        (without_shebang, "Programm hat kein ausführbares Format"),
        (without_interpreter, "Interpreter der Shebang-Zeile nicht gefunden"),
    ],
)
def test_program_start_failures_name_cause_and_path(run, tmp_path, prepare, message):
    path = tmp_path / "programm"
    prepare(path)
    action = ProgramAction(command=shlex.quote(str(path)))
    assert run(action) == ActionResult(False, f"{message}: {path}")


@pytest.mark.parametrize(
    "action,message",
    [
        (ProgramAction(command="openloupe-missing-program"), "Programm nicht gefunden"),
        (ProgramAction(command='echo "offen'), "Anführungszeichen sind nicht geschlossen"),
        (ProgramAction(command="echo a\0b"), "ungültige Zeichen"),
        (ProgramAction(app="org.example.App"), "Anwendung nicht verfügbar"),
        (ScriptAction("/missing", "'offen"), "Anführungszeichen sind nicht geschlossen"),
    ],
)
def test_unusable_input_is_reported_as_result(run, action, message):
    result = run(action)
    assert not result.ok
    assert message in result.message


def test_missing_home_is_not_reported_as_missing_program(run, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path / "missing"))
    result = run(ProgramAction(command="true"))
    assert result == ActionResult(False, f"Home-Verzeichnis nicht gefunden: {tmp_path / 'missing'}")


def test_incomplete_actions_never_start(runner):
    for action in (NoAction(), ProgramAction(), ScriptAction()):
        assert not runner.run(0, action)


def test_running_script_blocks_only_its_own_button(
    runner, results, make_script, tmp_path, wait_until
):
    script, gate, target = make_script(WAIT_FOR_GATE), tmp_path / "gate", tmp_path / "target"
    action = ScriptAction(str(script), shlex.join([str(gate), str(target)]))
    assert runner.run(0, action)
    assert runner.is_running(0)
    assert not runner.run(0, action)
    assert runner.run(1, action)
    gate.touch()
    wait_until(lambda: len(results) == 2)
    assert target.read_text() == "xx"
    assert runner.run(0, action)
    wait_until(lambda: len(results) == 3)


def test_running_program_does_not_block_another_start(
    runner, results, make_script, tmp_path, wait_until
):
    script, gate, target = make_script(WAIT_FOR_GATE), tmp_path / "gate", tmp_path / "target"
    action = ProgramAction(command=shlex.join([str(script), str(gate), str(target)]))
    assert runner.run(0, action)
    assert runner.run(0, action)
    wait_until(lambda: len(results) == 2)
    assert all(result.ok for _, _, result in results)
    gate.touch()
    wait_until(lambda: target.exists() and target.read_text() == "xx")


def test_forgotten_script_continues_without_result(
    runner, results, make_script, tmp_path, wait_until
):
    script, gate, target = make_script(WAIT_FOR_GATE), tmp_path / "gate", tmp_path / "target"
    runner.run(0, ScriptAction(str(script), shlex.join([str(gate), str(target)])))
    runner.forget(0)
    assert not runner.is_running(0)
    second = ScriptAction(str(make_script("pass", "second.py")))
    assert runner.run(0, second)
    gate.touch()
    wait_until(target.exists)
    wait_until(lambda: not runner._timer.isActive())
    assert [action for _, action, _ in results] == [second]


def test_script_continues_after_shutdown(runner, results, make_script, tmp_path, wait_until):
    script, gate, target = make_script(WAIT_FOR_GATE), tmp_path / "gate", tmp_path / "target"
    runner.run(0, ScriptAction(str(script), shlex.join([str(gate), str(target)])))
    runner.shutdown()
    gate.touch()
    wait_until(target.exists)
    assert results == []
