import os
import sys
import time
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from fake_keyboard import FakeKeyboardBackend  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from openloupe import (  # noqa: E402
    applications,
    desktop_entries,
    keyboard,
    keyboard_layout_macos,
    keys,
    protocol,
)
from openloupe.config import DEFAULT_CONFIGURATION  # noqa: E402
from openloupe.gui import MainWindow  # noqa: E402


@pytest.fixture(scope="session")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture(autouse=True)
def home(tmp_path_factory, monkeypatch):
    """Actions run in the home directory, which does not exist in the Nix sandbox."""
    path = tmp_path_factory.mktemp("home")
    monkeypatch.setenv("HOME", str(path))
    return path


@pytest.fixture(autouse=True)
def keyboard_backend(monkeypatch):
    """Tests must never press real keys or ask the user for access."""
    backend = FakeKeyboardBackend()
    monkeypatch.setattr(keyboard, "_backend_type", backend)
    return backend


@pytest.fixture(autouse=True)
def unknown_layout(monkeypatch):
    """Labels must not depend on the keyboard layout of whoever runs the tests."""
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    monkeypatch.setattr(keyboard_layout_macos, "layout_labels", dict)


@pytest.fixture
def linux_labels(monkeypatch):
    """Label keys as under Linux, whose modifier names differ from those under macOS."""
    monkeypatch.setattr(keys, "KEYS", keys.keys_for("linux"))


@pytest.fixture
def window(app, tmp_path, monkeypatch):
    # Every test is offline; tests must never discover or write to real hardware.
    monkeypatch.setattr(protocol, "discover", lambda: [])
    widget = MainWindow(tmp_path / "config.json", DEFAULT_CONFIGURATION)
    yield widget
    widget.close()
    app.processEvents()


@pytest.fixture
def wait_until(app):
    """Process Qt events until the condition holds, failing after a generous limit."""

    def wait(condition, timeout=10.0):
        deadline = time.monotonic() + timeout
        while not condition():
            assert time.monotonic() < deadline, "Timed out waiting for condition"
            QTest.qWait(10)

    return wait


@pytest.fixture
def make_script(tmp_path):
    """Create an executable Python script; /bin/bash is unavailable in the Nix sandbox."""

    def make(body, name="skript.py"):
        path = tmp_path / name
        path.write_text(f"#!{sys.executable}\n{body}\n", encoding="utf-8")
        path.chmod(0o755)
        return path

    return make


@pytest.fixture
def linux_applications(tmp_path, monkeypatch):
    """Empty application directories for the user and the system, used on every platform."""
    monkeypatch.setattr(applications, "_platform", desktop_entries)
    user, system = tmp_path / "data-user", tmp_path / "data-system"
    monkeypatch.setenv("XDG_DATA_HOME", str(user))
    monkeypatch.setenv("XDG_DATA_DIRS", str(system))
    for variable in ("LC_ALL", "LC_MESSAGES", "LANG", "XDG_CURRENT_DESKTOP"):
        monkeypatch.delenv(variable, raising=False)
    return SimpleNamespace(user=user / "applications", system=system / "applications")


@pytest.fixture
def add_application(linux_applications):
    """Write a desktop entry; its relative path without suffix becomes the identifier."""

    def add(name, system=False, **values):
        root = linux_applications.system if system else linux_applications.user
        path = root / f"{name}.desktop"
        path.parent.mkdir(parents=True, exist_ok=True)
        values = {"Type": "Application", "Name": name, "Exec": "true"} | values
        lines = ["[Desktop Entry]", *(f"{key}={value}" for key, value in values.items())]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return path

    return add


@pytest.fixture
def connect_to(monkeypatch):
    """Let the device worker find and open the given fake device."""

    def connect(device_type):
        monkeypatch.setattr(protocol, "discover", lambda: ["/dev/test"])
        monkeypatch.setattr(protocol, "LiveS", device_type)

    return connect


@pytest.fixture
def process_family(make_script, tmp_path):
    """A script that hangs together with a child process, and a check whether both are gone.

    Both keep a named pipe open, which reports its end only after its last writer has died.
    """
    pipe = tmp_path / "alive"
    os.mkfifo(pipe)
    reader = os.open(pipe, os.O_RDONLY | os.O_NONBLOCK)
    script = make_script(
        f"""
import os, time
alive = os.open({str(pipe)!r}, os.O_WRONLY)
os.fork()
os.write(alive, b"x")
time.sleep(30)
""",
        "family.py",
    )
    started = bytearray()

    def is_running():
        try:
            started.extend(os.read(reader, 10))
        except BlockingIOError:
            return len(started) == 2
        return False

    def has_ended():
        try:
            return os.read(reader, 10) == b""
        except BlockingIOError:
            return False

    yield SimpleNamespace(path=str(script), is_running=is_running, has_ended=has_ended)
    os.close(reader)
