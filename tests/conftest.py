import os
import sys
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtTest import QTest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from openloupe import protocol  # noqa: E402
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
def connect_to(monkeypatch):
    """Let the device worker find and open the given fake device."""

    def connect(device_type):
        monkeypatch.setattr(protocol, "discover", lambda: ["/dev/test"])
        monkeypatch.setattr(protocol, "LiveS", device_type)

    return connect
