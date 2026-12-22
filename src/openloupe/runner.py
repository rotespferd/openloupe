"""Start programs and scripts that outlive OpenLoupe and report their results."""

import errno
import os
import shlex
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal

from .actions import Action, ProgramAction, ScriptAction, is_complete
from .launch_environment import launch_environment

POLL_INTERVAL_MS = 50


@dataclass(frozen=True)
class ActionResult:
    ok: bool
    message: str


class LaunchError(Exception):
    """A start failure with a message for the user."""


class ActionRunner(QObject):
    """Run at most one script per button; programs only report whether they started."""

    # Button index, executed action, ActionResult. Never emitted before run() returns.
    finished = Signal(int, object, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._scripts: dict[int, tuple[ScriptAction, subprocess.Popen]] = {}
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
            if isinstance(action, ScriptAction):
                self._scripts[index] = (action, _start_script(action))
            else:
                self._unobserved.append(_start_program(action))
                self._start_results.append((index, action, ActionResult(True, "Gestartet")))
        except LaunchError as error:
            self._start_results.append((index, action, ActionResult(False, str(error))))
        self._timer.start()
        return True

    def is_running(self, index: int) -> bool:
        return index in self._scripts

    def forget(self, index: int) -> None:
        """Drop outstanding results of a button; its process keeps running."""
        if index in self._scripts:
            _, process = self._scripts.pop(index)
            self._unobserved.append(process)
        self._start_results = [result for result in self._start_results if result[0] != index]

    def shutdown(self) -> None:
        """Stop observing without ending any process."""
        self._timer.stop()

    def _poll(self) -> None:
        self._unobserved = [process for process in self._unobserved if process.poll() is None]
        results, self._start_results = self._start_results, []
        for index, (action, process) in list(self._scripts.items()):
            if process.poll() is not None:
                del self._scripts[index]
                results.append((index, action, _exit_result(process.returncode)))
        if not self._scripts and not self._unobserved:
            self._timer.stop()
        for result in results:
            self.finished.emit(*result)


def _exit_result(code: int) -> ActionResult:
    if code == 0:
        return ActionResult(True, "Erfolgreich beendet")
    if code < 0:
        return ActionResult(False, f"Durch Signal {-code} beendet")
    return ActionResult(False, f"Exit-Code {code}")


def _start_program(action: ProgramAction) -> subprocess.Popen:
    if action.app is not None:
        raise LaunchError(f"Anwendung nicht verfügbar: {action.app}")
    command = _split(action.command, "Befehl")
    program = command[0]
    try:
        return _spawn(command)
    except FileNotFoundError as error:
        if _program_exists(program):
            raise LaunchError(_missing_interpreter(program)) from error
        raise LaunchError(f"Programm nicht gefunden: {program}") from error
    except PermissionError as error:
        raise LaunchError(f"Programm ist nicht ausführbar: {program}") from error
    except OSError as error:
        if error.errno == errno.ENOEXEC:
            raise LaunchError(f"Programm hat kein ausführbares Format: {program}") from error
        raise LaunchError(f"Programm konnte nicht gestartet werden: {error}") from error


def _start_script(action: ScriptAction) -> subprocess.Popen:
    path = action.path
    arguments = _split(action.arguments, "Argumente")
    if not os.path.isfile(path):
        raise LaunchError(f"Skriptdatei nicht gefunden: {path}")
    if not os.access(path, os.X_OK):
        raise LaunchError(f"Skript ist nicht ausführbar: {path}")
    try:
        return _spawn([path, *arguments])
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


def _spawn(command: list[str]) -> subprocess.Popen:
    home = Path.home()
    if not home.is_dir():
        # Popen would report this like a missing program.
        raise LaunchError(f"Home-Verzeichnis nicht gefunden: {home}")
    try:
        # The own session and the missing pipes keep the process alive after OpenLoupe exits.
        return subprocess.Popen(
            command,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            cwd=home,
            env=launch_environment(),
            start_new_session=True,
        )
    except ValueError as error:
        raise LaunchError("Befehl oder Argumente enthalten ungültige Zeichen.") from error


def _program_exists(program: str) -> bool:
    if os.path.dirname(program):
        return (Path.home() / program).is_file()
    return shutil.which(program, path=launch_environment().get("PATH")) is not None


def _missing_interpreter(path: str) -> str:
    return f"Interpreter der Shebang-Zeile nicht gefunden: {path}"
