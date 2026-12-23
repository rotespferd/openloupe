import json
import shlex
from types import SimpleNamespace

import pytest

from openloupe import applications, output_process
from openloupe.actions import NoAction, OutputAction, ProgramAction, ScriptAction
from openloupe.applications import LaunchCommand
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
@pytest.mark.parametrize("action_type", [ScriptAction, OutputAction])
def test_script_start_failures_name_cause_and_path(run, tmp_path, prepare, message, action_type):
    path = tmp_path / "skript"
    prepare(path)
    assert run(action_type(str(path))) == ActionResult(False, f"{message}: {path}")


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


def test_application_uses_its_current_command_and_directory(
    run, add_application, make_script, tmp_path, wait_until
):
    script, target = make_script(WRITE_ARGUMENTS), tmp_path / "result.json"
    directory = tmp_path / "work"
    directory.mkdir()
    action = ProgramAction(app="app.desktop")
    add_application("app", Exec="openloupe-outdated-program")
    assert run(action) == ActionResult(False, "Programm nicht gefunden: openloupe-outdated-program")
    add_application("app", Exec=f'"{script}" "{target}" "zwei Worte" %U', Path=directory)
    assert run(action) == ActionResult(True, "Gestartet")
    wait_until(target.exists)
    assert json.loads(target.read_text()) == {
        "arguments": ["zwei Worte"],
        "cwd": str(directory.resolve()),
    }


def test_missing_working_directory_of_an_application_is_named(run, add_application):
    add_application("app", Path="/missing/directory")
    assert run(ProgramAction(app="app.desktop")) == ActionResult(
        False, "Arbeitsverzeichnis nicht gefunden: /missing/directory"
    )


@pytest.mark.parametrize(
    ("reports_start", "code", "expected"),
    [
        (True, 0, ActionResult(True, "Gestartet")),
        (True, 1, ActionResult(False, "Anwendung konnte nicht gestartet werden: Exit-Code 1")),
        (False, 1, ActionResult(True, "Gestartet")),
    ],
)
def test_exit_code_counts_only_for_commands_that_report_the_start(
    run, make_script, monkeypatch, reports_start, code, expected
):
    script = make_script(f"raise SystemExit({code})")
    command = LaunchCommand((str(script),), reports_start=reports_start)
    platform = SimpleNamespace(launch_command=lambda app_id: command)
    monkeypatch.setattr(applications, "_platform", platform)
    assert run(ProgramAction(app="org.example.App")) == expected


def test_missing_home_is_not_reported_as_missing_program(run, monkeypatch, tmp_path):
    monkeypatch.setenv("HOME", str(tmp_path / "missing"))
    result = run(ProgramAction(command="true"))
    assert result == ActionResult(False, f"Home-Verzeichnis nicht gefunden: {tmp_path / 'missing'}")


def test_incomplete_actions_never_start(runner):
    for action in (NoAction(), ProgramAction(), ScriptAction(), OutputAction()):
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


def test_output_is_captured_without_error_output(run, make_script):
    script = make_script(
        "import sys; print(sys.argv[1]); print('Warnung', file=sys.stderr); print('42 %')"
    )
    result = run(OutputAction(str(script), "'CPU 1'"))
    assert result == ActionResult(True, "Erfolgreich beendet", b"CPU 1\n42 %\n")


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("raise SystemExit(3)", "Exit-Code 3"),
        ("raise SystemExit('Sensor fehlt')", "Exit-Code 1: Sensor fehlt"),
        ("raise SystemExit('ä' * 900)", f"Exit-Code 1: {'ä' * 500}"),
        ("import os; os.kill(os.getpid(), 9)", "Durch Signal 9 beendet"),
    ],
)
def test_failed_output_script_reports_the_start_of_its_error_output(
    run, make_script, body, message
):
    assert run(OutputAction(str(make_script(f"print('x')\n{body}")))) == ActionResult(
        False, message
    )


def test_output_larger_than_a_pipe_does_not_block_the_script(run, make_script):
    script = make_script("import sys; sys.stdout.write('x' * 500_000)")
    assert run(OutputAction(str(script))).output == b"x" * 500_000


@pytest.mark.parametrize("stream", ["stdout", "stderr"])
def test_endless_output_is_aborted(run, runner, make_script, wait_until, stream):
    script = make_script(f"import sys\nwhile True: sys.{stream}.write('x' * 10_000)")
    assert run(OutputAction(str(script))) == ActionResult(False, "Ausgabe ist zu groß")
    wait_until(lambda: not runner.is_running(0))


def test_background_process_of_an_output_script_does_not_delay_the_result(run, make_script):
    script = make_script("import os, time\nif os.fork(): print('fertig')\nelse: time.sleep(3)")
    assert run(OutputAction(str(script))).output == b"fertig\n"


def test_timeout_ends_the_script_with_its_children(
    monkeypatch, runner, run, process_family, make_script, wait_until
):
    monkeypatch.setattr(output_process, "TIMEOUT_S", 1)
    result = run(OutputAction(process_family.path))
    assert result == ActionResult(False, "Zeitüberschreitung nach 1 Sekunden")
    wait_until(process_family.has_ended)
    wait_until(lambda: not runner.is_running(0))
    assert run(OutputAction(str(make_script("print('ok')")))).output == b"ok\n"


def test_forget_ends_an_output_script_with_its_children(
    runner, results, process_family, wait_until
):
    runner.run(0, OutputAction(process_family.path))
    wait_until(process_family.is_running)
    runner.forget(0)
    assert not runner.is_running(0)
    wait_until(process_family.has_ended)
    wait_until(lambda: not runner._timer.isActive())
    assert results == []


def test_shutdown_ends_only_output_scripts(
    runner, results, process_family, make_script, tmp_path, wait_until
):
    script, gate, target = make_script(WAIT_FOR_GATE), tmp_path / "gate", tmp_path / "target"
    arguments = shlex.join([str(gate), str(target)])
    runner.run(0, OutputAction(process_family.path))
    runner.run(1, ScriptAction(str(script), arguments))
    runner.run(2, ProgramAction(command=f"{shlex.quote(str(script))} {arguments}"))
    wait_until(process_family.is_running)
    runner.shutdown()
    wait_until(process_family.has_ended)
    gate.touch()
    wait_until(lambda: target.exists() and target.read_text() == "xx")
