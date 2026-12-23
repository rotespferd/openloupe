"""Start programs and scripts and report their results.

They outlive OpenLoupe, except for scripts whose output is displayed.
"""

import contextlib
import errno
import os
import shlex
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

from PySide6.QtCore import QObject, QTimer, Signal

from .actions import Action, OutputAction, ProgramAction, ScriptAction, is_complete
from .applications import ApplicationError, LaunchCommand, launch_command
from .launch_environment import find_program, launch_environment
from .output_process import OutputProcess

POLL_INTERVAL_MS = 50
MAX_ERROR_TEXT_LENGTH = 500
SHUTDOWN_WAIT_S = 1


@dataclass(frozen=True)
class ActionResult:
    ok: bool
    message: str
    output: bytes | None = None  # Only for a successful OutputAction.


PROGRAM_STARTED = ActionResult(True, "Gestartet")


class LaunchError(Exception):
    """A start failure with a message for the user."""


class ActionRunner(QObject):
    """Run at most one script per button; programs only report whether they started."""

    # Button index, executed action, ActionResult. Never emitted before run() returns.
    finished = Signal(int, object, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        # Scripts, and commands that only hand over to an application.
        self._observed: dict[int, tuple[ScriptAction | ProgramAction, subprocess.Popen]] = {}
        self._outputs: dict[int, tuple[OutputAction, OutputProcess]] = {}
        # Polled only to reap them; nobody waits for their result.
        self._unobserved: list[subprocess.Popen] = []
        self._start_results: list[tuple[int, Action, ActionResult]] = []
        self._timer = QTimer(self)
        self._timer.setInterval(POLL_INTERVAL_MS)
        self._timer.timeout.connect(self._poll)

    def run(self, index: int, action: Action) -> bool:
        """Start a complete action unless a script of this button is still running."""
        if self.is_running(index) or not is_complete(action):
            return False
        try:
            if isinstance(action, OutputAction):
                self._outputs[index] = (action, _start_output_script(action))
            elif isinstance(action, ScriptAction):
                self._observed[index] = (action, _start_script(action))
            else:
                self._start_program(index, action)
        except LaunchError as error:
            self._start_results.append((index, action, ActionResult(False, str(error))))
        self._timer.start()
        return True

    def is_running(self, index: int) -> bool:
        return index in self._observed or index in self._outputs

    def forget(self, index: int) -> None:
        """Drop outstanding results of a button and end its output script, but nothing else."""
        if index in self._observed:
            _, process = self._observed.pop(index)
            self._unobserved.append(process)
        if index in self._outputs:
            _, script = self._outputs.pop(index)
            script.abort()
            script.close()
            self._unobserved.append(script.process)
        self._start_results = [result for result in self._start_results if result[0] != index]

    def shutdown(self) -> None:
        """Stop observing and end output scripts; everything else keeps running."""
        self._timer.stop()
        scripts = [script for _, script in self._outputs.values()]
        self._outputs.clear()
        for script in scripts:
            script.abort()
        for script in scripts:
            # A process stuck in the kernel must not keep the application from closing.
            with contextlib.suppress(subprocess.TimeoutExpired):
                script.process.wait(SHUTDOWN_WAIT_S)
            script.close()

    def _start_program(self, index: int, action: ProgramAction) -> None:
        command = _program_command(action)
        process = _start_command(command)
        if command.reports_start:
            self._observed[index] = (action, process)
        else:
            self._unobserved.append(process)
            self._start_results.append((index, action, PROGRAM_STARTED))

    def _poll(self) -> None:
        self._unobserved = [process for process in self._unobserved if process.poll() is None]
        results, self._start_results = self._start_results, []
        for index, (action, process) in list(self._observed.items()):
            if process.poll() is not None:
                del self._observed[index]
                is_script = isinstance(action, ScriptAction)
                result = _exit_result if is_script else _handover_result
                results.append((index, action, result(process.returncode)))
        results += self._poll_outputs()
        if not self._observed and not self._outputs and not self._unobserved:
            self._timer.stop()
        for result in results:
            self.finished.emit(*result)

    def _poll_outputs(self) -> list[tuple[int, Action, ActionResult]]:
        results = []
        for index, (action, script) in list(self._outputs.items()):
            ended = script.has_ended()
            if not script.aborted:
                if (reason := script.exceeded_limit()) is not None:
                    script.abort()
                    results.append((index, action, ActionResult(False, reason)))
                elif ended:
                    results.append((index, action, _output_result(script)))
            # An aborted script counts as running until it is really gone.
            if ended:
                script.close()
                del self._outputs[index]
        return results


def _exit_result(code: int) -> ActionResult:
    if code == 0:
        return ActionResult(True, "Erfolgreich beendet")
    if code < 0:
        return ActionResult(False, f"Durch Signal {-code} beendet")
    return ActionResult(False, f"Exit-Code {code}")


def _handover_result(code: int) -> ActionResult:
    if code == 0:
        return PROGRAM_STARTED
    reason = _exit_result(code).message
    return ActionResult(False, f"Anwendung konnte nicht gestartet werden: {reason}")


def _output_result(script: OutputProcess) -> ActionResult:
    result = _exit_result(script.process.returncode)
    if result.ok:
        return ActionResult(True, result.message, script.output())
    error_output = script.error_output()[:MAX_ERROR_TEXT_LENGTH]
    return ActionResult(
        False, f"{result.message}: {error_output}" if error_output else result.message
    )


def _program_command(action: ProgramAction) -> LaunchCommand:
    if action.app is None:
        return LaunchCommand(tuple(_split(action.command, "Befehl")))
    try:
        return launch_command(action.app)
    except ApplicationError as error:
        raise LaunchError(str(error)) from error


def _start_command(command: LaunchCommand) -> subprocess.Popen:
    program = command.argv[0]
    directory = command.cwd or Path.home()
    try:
        return _spawn(command.argv, cwd=directory)
    except FileNotFoundError as error:
        if _program_exists(program, directory):
            raise LaunchError(_missing_interpreter(program)) from error
        raise LaunchError(f"Programm nicht gefunden: {program}") from error
    except PermissionError as error:
        raise LaunchError(f"Programm ist nicht ausführbar: {program}") from error
    except OSError as error:
        if error.errno == errno.ENOEXEC:
            raise LaunchError(f"Programm hat kein ausführbares Format: {program}") from error
        raise LaunchError(f"Programm konnte nicht gestartet werden: {error}") from error


def _start_output_script(action: OutputAction) -> OutputProcess:
    try:
        return OutputProcess(lambda stdout, stderr: _start_script(action, stdout, stderr))
    except OSError as error:
        raise LaunchError(f"Ausgabe konnte nicht erfasst werden: {error}") from error


def _start_script(
    action: ScriptAction | OutputAction,
    stdout: BinaryIO | int = subprocess.DEVNULL,
    stderr: BinaryIO | int = subprocess.DEVNULL,
) -> subprocess.Popen:
    path = action.path
    arguments = _split(action.arguments, "Argumente")
    if not os.path.isfile(path):
        raise LaunchError(f"Skriptdatei nicht gefunden: {path}")
    if not os.access(path, os.X_OK):
        raise LaunchError(f"Skript ist nicht ausführbar: {path}")
    try:
        return _spawn([path, *arguments], stdout, stderr)
    except FileNotFoundError as error:
        raise LaunchError(_missing_interpreter(path)) from error
    except OSError as error:
        if error.errno == errno.ENOEXEC:
            raise LaunchError(f"Skript hat keine gültige Shebang-Zeile: {path}") from error
        raise LaunchError(f"Skript konnte nicht gestartet werden: {error}") from error


def _split(text: str, label: str) -> list[str]:
    try:
        return shlex.split(text)
    except ValueError as error:
        raise LaunchError(f"{label}: Anführungszeichen sind nicht geschlossen.") from error


def _spawn(
    command: Sequence[str],
    stdout: BinaryIO | int = subprocess.DEVNULL,
    stderr: BinaryIO | int = subprocess.DEVNULL,
    cwd: Path | None = None,
) -> subprocess.Popen:
    directory = cwd or Path.home()
    if not directory.is_dir():
        # Popen would report this like a missing program.
        label = "Home-Verzeichnis" if directory == Path.home() else "Arbeitsverzeichnis"
        raise LaunchError(f"{label} nicht gefunden: {directory}")
    try:
        # The own session and the missing pipes keep the process alive after OpenLoupe exits.
        return subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=stdout,
            stderr=stderr,
            cwd=directory,
            env=launch_environment(),
            start_new_session=True,
        )
    except ValueError as error:
        raise LaunchError("Befehl oder Argumente enthalten ungültige Zeichen.") from error


def _program_exists(program: str, directory: Path) -> bool:
    if os.path.dirname(program):
        return (directory / program).is_file()
    return find_program(program) is not None


def _missing_interpreter(path: str) -> str:
    return f"Interpreter der Shebang-Zeile nicht gefunden: {path}"
