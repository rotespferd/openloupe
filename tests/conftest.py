import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from openloupe import protocol  # noqa: E402
from openloupe.config import DEFAULT_CONFIGURATION  # noqa: E402
from openloupe.gui import MainWindow  # noqa: E402


@pytest.fixture(scope="session")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def window(app, tmp_path, monkeypatch):
    # Every test is offline; tests must never discover or write to real hardware.
    monkeypatch.setattr(protocol, "discover", lambda: [])
    widget = MainWindow(tmp_path / "config.json", DEFAULT_CONFIGURATION)
    yield widget
    widget.close()
    app.processEvents()
