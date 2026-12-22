from dataclasses import replace

from PySide6.QtGui import QImage, QPainter, QPalette
from PySide6.QtTest import QTest

from openloupe import protocol
from openloupe.config import (
    DEFAULT_ACTIONS,
    DEFAULT_BUTTONS,
    ButtonAppearance,
    Configuration,
    load_config,
    save_config,
)
from openloupe.gui import MainWindow
from openloupe.icon_picker import ENTRY_ROLE
from openloupe.icons import IconCatalog


def select_icon(window, icon_id):
    window.icon_editor.choose.click()
    dialog = window.icon_editor.dialog
    entry = window.icon_catalog.resolve(icon_id)
    row = dialog.model.entries.index(entry)
    dialog.view.setCurrentIndex(dialog.proxy.mapFromSource(dialog.model.index(row)))
    assert dialog.view.currentIndex().data(ENTRY_ROLE).id == icon_id
    dialog.confirm.click()


def test_four_content_combinations_and_independent_removal(window):
    window.select_key(8)
    window.hex_edited("#123456")
    plain = window.rendered[8].image
    window.text_editor.text.setPlainText("Grüße")
    text = window.rendered[8].image
    select_icon(window, "phosphor:house")
    both = window.rendered[8].image
    assert window.buttons_config[8].icon == "phosphor:house"
    window.text_editor.text.setPlainText("")
    icon = window.rendered[8].image
    assert window.buttons_config[8].icon == "phosphor:house"
    assert all(a != b for a, b in ((plain, text), (plain, icon), (text, both), (icon, both)))
    window.icon_editor.remove.click()
    assert window.rendered[8].image == plain
    assert window.buttons_config[8].background == "#123456"
    window.text_editor.text.setPlainText("Keep")
    select_icon(window, "simple-icons:python")
    window.icon_editor.remove.click()
    assert window.buttons_config[8].text == "Keep"
    assert window.buttons_config[:8] + window.buttons_config[9:] == DEFAULT_BUTTONS[:14]


def test_selection_and_cancel_never_mutate_assignment(window):
    select_icon(window, "phosphor:house")
    previous, revision = window.buttons_config, window.revision
    window.icon_editor.choose.click()
    dialog = window.icon_editor.dialog
    assert dialog.isModal()
    dialog.search.setText("arrow")
    dialog.view.setCurrentIndex(dialog.proxy.index(0, 0))
    dialog.reject()
    assert window.buttons_config == previous
    assert window.revision == revision
    window.icon_editor.choose.click()
    old_dialog = window.icon_editor.dialog
    window.select_key(1)
    assert window.icon_editor.dialog is None
    old_dialog.icon_selected.emit("phosphor:arrow-up")
    assert window.buttons_config == previous
    for index in (5, 0, 9):
        window.select_key(index)
        assert window.icon_editor.icon_id == previous[index].icon
        assert window.icon_editor.position.currentData() == previous[index].text_position
    assert window.revision == revision


def test_position_and_foreground_controls_update_both_contents(window):
    window.text_editor.text.setPlainText("I")
    select_icon(window, "phosphor:house")
    below = window.tiles[0]
    window.icon_editor.position.setCurrentIndex(1)
    assert window.buttons_config[0].text_position == "above"
    assert window.tiles[0] != below
    window.set_color(0, "#000000")
    assert window.icon_editor.preview.palette().color(QPalette.ColorRole.Window).name() == "#000000"
    white_ink = window.tiles[0]
    window.text_editor.automatic.setChecked(False)
    window.text_editor.hex_edited("#00FF00")
    manual = window.tiles[0]
    assert manual != white_ink
    window.set_color(0, "#FFFFFF")
    assert window.buttons_config[0].foreground == "#00FF00"
    window.text_editor.automatic.setChecked(True)
    assert window.buttons_config[0].foreground is None
    assert window.tiles[0] != manual


def test_unknown_icon_warns_and_survives_color_edit_and_restart(window, app):
    missing = replace(window.buttons_config[0], text="Keep", icon="phosphor:unknown-test")
    window.set_button(0, missing)
    assert window.rendered[0].icon_missing
    assert not window.icon_editor.missing.isHidden()
    window.set_color(0, "#123456")
    window.persist()
    widget = MainWindow(window.config_path, load_config(window.config_path))
    try:
        assert widget.buttons_config[0] == replace(missing, background="#123456")
        assert widget.rendered[0].icon_missing
    finally:
        widget.close()
        app.processEvents()


def test_complete_offline_restart_and_simulated_device_output(window, app, monkeypatch):
    window.select_key(4)
    window.hex_edited("#123456")
    window.text_editor.text.setPlainText("Ä\nÖ")
    select_icon(window, "simple-icons:python")
    window.icon_editor.position.setCurrentIndex(1)
    window.text_editor.automatic.setChecked(False)
    window.text_editor.hex_edited("#FFFFFF")
    QTest.qWait(250)
    expected = window.buttons_config
    assert load_config(window.config_path).buttons == expected
    widget = MainWindow(window.config_path, load_config(window.config_path))
    widget.worker.stop()
    widget.worker.wait()
    from openloupe.device import DeviceWorker

    worker = DeviceWorker(widget.tiles)
    drawn = []

    class Device:
        def __init__(self, *args):
            pass

        def connect(self):
            pass

        def version(self):
            return "0.1.4"

        def draw(self, tiles, previous):
            drawn.append(tiles)
            worker.stop()

        def close(self):
            pass

    try:
        monkeypatch.setattr(protocol, "discover", lambda: ["/dev/test"])
        monkeypatch.setattr(protocol, "LiveS", Device)
        worker.run()
        assert drawn == [window.tiles] == [widget.tiles]
        assert widget.buttons_config == expected
        preview = QImage(90, 90, QImage.Format.Format_RGB32)
        painter = QPainter(preview)
        widget.rendered[4].paint_preview(painter)
        painter.end()
        assert preview == widget.rendered[4].image == window.rendered[4].image
    finally:
        widget.close()
        app.processEvents()


def test_icon_transfer_ack_and_save_failure_remain_separate(window, monkeypatch):
    def fail(*args):
        raise OSError("disk error")

    select_icon(window, "phosphor:house")
    with monkeypatch.context() as patch:
        patch.setattr("openloupe.gui.save_config", fail)
        assert not window.persist()
        window.synchronized(window.revision - 1)
        assert "ausstehend" in window.transfer.text()
        window.synchronized(window.revision)
        assert "bestätigt" in window.transfer.text()
        assert "fehlgeschlagen" in window.saved.text()
        assert window.dirty
    assert window.persist()


def test_both_namespaces_positions_and_alias_identity_roundtrip(tmp_path):
    catalog = IconCatalog()
    alias_catalog = IconCatalog(catalog.entries, {"phosphor:old-house": "phosphor:house"})
    for icon in ("phosphor:house", "simple-icons:python", "phosphor:old-house"):
        for position in ("above", "below"):
            appearance = ButtonAppearance(icon=icon, text="Grüße", text_position=position)
            path = tmp_path / "config.json"
            save_config(path, Configuration((appearance,) * 15, DEFAULT_ACTIONS))
            assert load_config(path).buttons == (appearance,) * 15
            assert alias_catalog.svg(load_config(path).buttons[0].icon)
