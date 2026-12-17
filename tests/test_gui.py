import json
from dataclasses import replace
from itertools import pairwise

import pytest
from PySide6.QtGui import QCloseEvent, QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QColorDialog

from openloupe import protocol
from openloupe.config import DEFAULT_BUTTONS, DEFAULT_COLORS, load_config
from openloupe.gui import MainWindow
from openloupe.rendering import render_button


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
        assert side >= 76
        sidebar_left = window.sidebar.mapTo(window, window.sidebar.rect().topLeft()).x()
        deck_right = window.buttons[-1].mapTo(window, window.buttons[-1].rect().topRight()).x()
        assert deck_right < sidebar_left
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


def test_click_selects_without_opening_picker_and_only_edits_that_button(window):
    window.buttons[8].click()
    assert window.dialog is None
    assert window.selected == 8
    assert [button.isChecked() for button in window.buttons] == [i == 8 for i in range(15)]
    window.hex_edited("#abcdef")
    assert window.buttons_config[8].background == "#ABCDEF"
    assert window.buttons_config[:8] + window.buttons_config[9:] == DEFAULT_BUTTONS[:14]
    window.buttons[8].click()
    assert window.buttons[8].isChecked()


def test_selection_blocks_field_signals_and_discards_partial_hex(window):
    window.set_color(1, "#123456")
    revision = window.revision
    field_changes = []
    window.hex.textChanged.connect(field_changes.append)
    window.select_key(1)
    assert field_changes == []
    assert window.hex.text() == "#123456"
    assert window.revision == revision
    window.hex_edited("#12")
    window.finish_hex()
    assert window.hex.text() == "#123456"
    window.set_color(1, "#123456")
    assert window.revision == revision


def test_dialog_selection_change_restores_only_original_background(window):
    window.open_picker(4)
    dialog = window.dialog
    dialog.setCurrentColor("#FF0000")
    appearance = replace(
        window.buttons_config[4],
        text="Keep me",
        icon="phosphor:house",
        foreground="#ABCDEF",
        text_position="above",
    )
    window.set_button(4, appearance)
    window.set_color(9, "#00FF00")
    window.select_key(9)
    assert window.dialog is None
    assert window.buttons_config[4] == replace(appearance, background=DEFAULT_COLORS[4])
    assert window.colors[9] == "#00FF00"
    assert window.hex.text() == "#00FF00"
    # Delayed events from a closed dialog must never overwrite a later edit.
    window.set_color(4, "#0000FF")
    dialog.currentColorChanged.emit(QColor("#FFFFFF"))
    assert window.colors[4] == "#0000FF"


def test_reopening_picker_rejects_old_dialog_and_accept_keeps_latest_color(window):
    window.open_picker(3)
    old = window.dialog
    old.setCurrentColor("#FF0000")
    window.open_picker(3)
    assert window.colors[3] == DEFAULT_COLORS[3]
    current = window.dialog
    old.finished.emit(0)
    assert window.dialog is current
    current.setCurrentColor("#ABCDEF")
    current.accept()
    assert window.dialog is None
    assert window.colors[3] == "#ABCDEF"


def test_existing_v1_is_unchanged_until_edit_and_preserves_positions(app, tmp_path, monkeypatch):
    monkeypatch.setattr(protocol, "discover", lambda: [])
    path = tmp_path / "v1.json"
    colors = [f"#{index:06X}" for index in range(15)]
    path.write_text(json.dumps({"version": 1, "device": "loupedeck-live-s", "colors": colors}))
    original = path.read_bytes()
    widget = MainWindow(path, load_config(path))
    try:
        assert not widget.dirty
        assert widget.colors == tuple(colors)
        assert widget.worker._tiles == tuple(
            render_button(button).rgb565 for button in widget.buttons_config
        )
        widget.buttons[14].click()
        widget.open_picker(14)
        widget.dialog.reject()
    finally:
        widget.close()
    assert path.read_bytes() == original

    widget = MainWindow(path, load_config(path))
    try:
        widget.select_key(7)
        widget.hex_edited("#ABCDEF")
    finally:
        widget.close()
    loaded = load_config(path)
    assert json.loads(path.read_text())["version"] == 2
    assert [button.background for button in loaded] == colors[:7] + ["#ABCDEF"] + colors[8:]
    assert all(button.text == "" and button.icon is None for button in loaded)
    app.processEvents()


def test_background_change_preserves_other_fields_and_worker_tiles(window, monkeypatch):
    appearance = replace(
        DEFAULT_BUTTONS[5],
        text="  Grüße\n  ",
        icon="simple-icons:unknown",
        foreground="#123456",
        text_position="above",
    )
    window.set_button(5, appearance)
    sent = []
    monkeypatch.setattr(
        window.worker, "set_tiles", lambda tiles, revision: sent.append((tiles, revision))
    )
    window.set_color(5, "#ABCDEF")
    assert window.buttons_config[5] == replace(appearance, background="#ABCDEF")
    assert sent == [(window.tiles, window.revision)]
    window.persist()
    assert load_config(window.config_path) == window.buttons_config


def test_save_failure_keeps_window_open_and_dirty(window, monkeypatch):
    window.set_color(2, "#FFFFFF")
    original = window.config_path.read_bytes()

    def fail(*args):
        raise OSError("disk error")

    with monkeypatch.context() as patch:
        patch.setattr("openloupe.gui.save_config", fail)
        patch.setattr("openloupe.gui.QMessageBox.warning", lambda *args: None)
        event = QCloseEvent()
        window.closeEvent(event)
        assert not event.isAccepted()
        assert window.dirty
        assert "fehlgeschlagen" in window.saved.text()
        assert window.config_path.read_bytes() == original
    assert window.persist()


def test_hex_typing_saves_automatically_after_valid_input(window):
    window.buttons[6].click()
    window.hex.selectAll()
    QTest.keyClicks(window.hex, "#12")
    assert window.buttons_config == DEFAULT_BUTTONS
    QTest.keyClicks(window.hex, "abef")
    assert window.colors[6] == "#12ABEF"
    QTest.qWait(250)
    assert not window.dirty
    assert load_config(window.config_path) == window.buttons_config


def test_preview_and_worker_share_single_render_output(window, monkeypatch):
    calls, sent = [], []

    def render(appearance):
        result = render_button(appearance)
        calls.append(result)
        return result

    monkeypatch.setattr("openloupe.gui.render_button", render)
    monkeypatch.setattr(
        window.worker, "set_tiles", lambda tiles, revision: sent.append((tiles, revision))
    )
    window.set_button(7, replace(window.buttons_config[7], text="Ä\nÖ"))
    assert len(calls) == 1
    assert window.buttons[7].image is calls[0].image
    assert window.rendered[7] is calls[0]
    assert sent == [(window.tiles, window.revision)]
    assert sent[0][0][7] is calls[0].rgb565
    assert all(type(tile) is bytes for tile in sent[0][0])
    button = window.buttons[7]
    button.setFixedSize(90, 90)
    button.setChecked(False)
    button.clearFocus()
    preview = button.grab().toImage()
    assert all(
        preview.pixelColor(x, y) == calls[0].image.pixelColor(x, y)
        for y in range(90)
        for x in range(90)
    )
    assert button.text() == ""
    assert "Touchfläche 8" in button.toolTip()
    assert "Zeile 2, Spalte 3" in button.accessibleDescription()


def test_same_pixels_still_publish_new_revision(window, monkeypatch):
    sent = []
    monkeypatch.setattr(
        window.worker, "set_tiles", lambda tiles, revision: sent.append((tiles, revision))
    )
    previous = window.tiles
    window.set_button(0, replace(window.buttons_config[0], text=" \n "))
    assert window.tiles == previous
    assert sent == [(previous, 1)]
    window.synchronized(0)
    assert "ausstehend" in window.transfer.text()
    window.synchronized(1)
    assert "bestätigt" in window.transfer.text()
