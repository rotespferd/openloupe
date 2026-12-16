import pytest
from PySide6.QtWidgets import QColorDialog

from openloupe import protocol
from openloupe.config import DEFAULT_COLORS, load_config
from openloupe.gui import MainWindow


@pytest.fixture
def window(app, tmp_path, monkeypatch):
    # Every test is offline; tests must never discover or write to real hardware.
    monkeypatch.setattr(protocol, "discover", lambda: [])
    widget = MainWindow(tmp_path / "config.json", DEFAULT_COLORS)
    yield widget
    widget.close()
    app.processEvents()


def test_offline_edit_persists_and_layout_matches_device(window):
    assert len(window.buttons) == 15
    window.select_key(14)
    window.hex_edited("#abcdef")
    window.hex_edited("#12")
    assert window.colors[14] == "#ABCDEF"
    window.persist()
    assert load_config(window.config_path)[14] == "#ABCDEF"
    assert window.buttons[14].isChecked()
    assert window.selection.text() == "Touchfläche 15"


def test_picker_live_preview_and_cancel_restore(window):
    window.open_picker(4)
    assert isinstance(window.dialog, QColorDialog)
    window.dialog.setCurrentColor("#FF0000")
    assert window.colors[4] == "#FF0000"
    window.dialog.reject()
    assert window.colors[4] == DEFAULT_COLORS[4]
    window.persist()
    assert load_config(window.config_path) == DEFAULT_COLORS


def test_old_ack_does_not_claim_latest_colors_synced(window):
    window.set_color(1, "#FF0000")
    window.synchronized(0)
    assert "ausstehend" in window.transfer.text()
    window.synchronized(1)
    assert "bestätigt" in window.transfer.text()
    window.device_status("Offline")
    assert "ausstehend" in window.transfer.text()
