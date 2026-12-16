from itertools import pairwise

import pytest
from PySide6.QtWidgets import QColorDialog

from openloupe import protocol
from openloupe.config import DEFAULT_BUTTONS, DEFAULT_COLORS, load_config
from openloupe.gui import MainWindow


@pytest.fixture
def window(app, tmp_path, monkeypatch):
    # Every test is offline; tests must never discover or write to real hardware.
    monkeypatch.setattr(protocol, "discover", lambda: [])
    widget = MainWindow(tmp_path / "config.json", DEFAULT_BUTTONS)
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
    assert load_config(window.config_path)[14].background == "#ABCDEF"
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
    assert load_config(window.config_path) == DEFAULT_BUTTONS


def test_old_ack_does_not_claim_latest_colors_synced(window):
    window.set_color(1, "#FF0000")
    window.synchronized(0)
    assert "ausstehend" in window.transfer.text()
    window.synchronized(1)
    assert "bestätigt" in window.transfer.text()
    window.device_status("Offline")
    assert "ausstehend" in window.transfer.text()


def test_touch_buttons_remain_square_when_window_is_resized(window, app):
    window.show()
    sizes = []
    for width, height in [(1200, 600), (800, 1000), (760, 580), (1000, 800)]:
        window.resize(width, height)
        app.processEvents()
        dimensions = {(button.width(), button.height()) for button in window.buttons}
        assert len(dimensions) == 1
        side, other_side = dimensions.pop()
        assert side == other_side
        sizes.append(side)
        for row in range(3):
            buttons = window.buttons[row * 5 : row * 5 + 5]
            assert len({button.y() for button in buttons}) == 1
            assert all(left.geometry().right() < right.x() for left, right in pairwise(buttons))
        for column in range(5):
            buttons = window.buttons[column::5]
            assert len({button.x() for button in buttons}) == 1
            assert all(top.geometry().bottom() < bottom.y() for top, bottom in pairwise(buttons))
    assert len(set(sizes)) > 1
