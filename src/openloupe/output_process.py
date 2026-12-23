"""A running script whose output is captured and which never outlives its limits."""

import contextlib
import os
import signal
import subprocess
import tempfile
import time
from collections.abc import Callable
from typing import BinaryIO

TIMEOUT_S = 10
MAX_OUTPUT_BYTES = 1024 * 1024


class OutputProcess:
    """Capture into unnamed files, not pipes.

    Nobody has to read them while the script runs, and a background process that inherited
    them cannot delay the result.
    """

    def __init__(self, start: Callable[[BinaryIO, BinaryIO], subprocess.Popen]):
        """Call start with the files for standard output and error; its errors pass through."""
        self.aborted = False
        with contextlib.ExitStack() as files:
            self._stdout = files.enter_context(tempfile.TemporaryFile(buffering=0))
            self._stderr = files.enter_context(tempfile.TemporaryFile(buffering=0))
            self.process = start(self._stdout, self._stderr)
            self._files = files.pop_all()  # Started: keep the files open until close().
        self._deadline = time.monotonic() + TIMEOUT_S

    def has_ended(self) -> bool:
        return self.process.poll() is not None

    def exceeded_limit(self) -> str | None:
        """Describe the limit the script broke, if any."""
        sizes = [os.fstat(file.fileno()).st_size for file in (self._stdout, self._stderr)]
        if max(sizes) > MAX_OUTPUT_BYTES:
            return "Ausgabe ist zu groß"
        if not self.has_ended() and time.monotonic() >= self._deadline:
            return f"Zeitüberschreitung nach {TIMEOUT_S} Sekunden"
        return None

    def output(self) -> bytes:
        return _content(self._stdout)

    def error_output(self) -> str:
        return _content(self._stderr).decode("utf-8", errors="replace").strip()

    def abort(self) -> None:
        """Kill the script and its children without waiting; has_ended() reaps it later."""
        self.aborted = True
        # Until the script is reaped, its process ID cannot belong to anyone else.
        if self.process.returncode is None:
            # macOS refuses to signal a group that consists only of an unreaped process.
            with contextlib.suppress(ProcessLookupError, PermissionError):
                os.killpg(self.process.pid, signal.SIGKILL)

    def close(self) -> None:
        self._files.close()


def _content(file: BinaryIO) -> bytes:
    # The script shares the file position, so read without moving it.
    return os.pread(file.fileno(), MAX_OUTPUT_BYTES, 0)
