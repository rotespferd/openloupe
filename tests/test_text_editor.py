from dataclasses import replace

from PySide6.QtGui import QColor, QTextCursor
from PySide6.QtTest import QTest

from openloupe.config import load_config
from openloupe.gui import MainWindow
from openloupe.rendering import foreground_color


def test_text_input_is_live_literal_and_preserved_after_restart(window, app):
    window.select_key(3)
    editor = window.text_editor
    text = "  Grüße\n\n<b>Öffnen</b>  "
    editor.text.insertPlainText(text)
    assert window.buttons_config[3].text == text
    assert all(button.text == "" for i, button in enumerate(window.buttons_config) if i != 3)
    assert window.rendered[3].image != window.rendered[0].image
    editor.automatic.click()
    editor.hex.selectAll()
    QTest.keyClicks(editor.hex, "#12abef")
    assert window.buttons_config[3].foreground == "#12ABEF"
    QTest.qWait(250)
    assert not window.dirty
    loaded = load_config(window.config_path)
    assert loaded.buttons == window.buttons_config
    restored = MainWindow(window.config_path, loaded)
    try:
        restored.select_key(3)
        assert restored.text_editor.text.toPlainText() == text
        assert restored.text_editor.hex.text() == "#12ABEF"
        assert restored.tiles == window.tiles
    finally:
        restored.close()
    app.processEvents()


def test_selection_preserves_text_cursor_and_blocks_changes(window):
    editor = window.text_editor
    editor.text.insertPlainText("First")
    editor.text.moveCursor(QTextCursor.MoveOperation.Start)
    editor.text.insertPlainText("Second ")
    assert editor.text.textCursor().position() == 7
    window.set_button(1, replace(window.buttons_config[1], text="Other"))
    revision = window.revision
    signals = []
    editor.text.textChanged.connect(lambda: signals.append(True))
    window.select_key(1)
    assert editor.text.toPlainText() == "Other"
    assert not signals
    assert window.revision == revision
    editor.text.undo()
    assert window.buttons_config[0].text == "Second First"
    assert window.buttons_config[1].text == "Other"
    editor.text.insertPlainText("!")
    assert window.buttons_config[1].text == "!Other"
    window.select_key(0)
    assert editor.text.toPlainText() == "Second First"


def test_overflow_warning_follows_selected_button_and_disappears_when_text_fits(window, app):
    window.show()
    app.processEvents()
    editor = window.text_editor
    assert not editor.overflow.isVisible()
    text = "Langer Text " * 1000
    editor.text.setPlainText(text)
    assert window.buttons_config[0].text == text
    assert editor.overflow.isVisible()
    assert "unvollständig" in editor.overflow.text()
    window.select_key(1)
    assert not editor.overflow.isVisible()
    assert editor.text.toPlainText() == ""
    window.select_key(0)
    assert editor.overflow.isVisible()
    assert editor.text.toPlainText() == text
    editor.text.setPlainText("Kurz")
    assert not editor.overflow.isVisible()
    editor.text.clear()
    assert window.buttons_config[0].text == ""


def test_foreground_automatic_manual_hex_and_background_changes(window):
    editor = window.text_editor
    window.set_color(0, "#000000")
    assert editor.automatic.isChecked()
    assert editor.hex.text() == "#FFFFFF"
    assert not editor.hex.isEnabled()
    window.set_color(0, "#FFFFFF")
    assert editor.hex.text() == "#000000"
    editor.automatic.click()
    assert editor.hex.isEnabled()
    assert window.buttons_config[0].foreground == "#000000"
    editor.hex.selectAll()
    QTest.keyClicks(editor.hex, "#12")
    assert window.buttons_config[0].foreground == "#000000"
    editor.finish_hex()
    assert editor.hex.text() == "#000000"
    editor.hex.selectAll()
    QTest.keyClicks(editor.hex, "#fedcba")
    assert window.buttons_config[0].foreground == "#FEDCBA"
    window.set_color(0, "#000000")
    assert editor.hex.text() == "#FEDCBA"
    editor.automatic.click()
    assert window.buttons_config[0].foreground is None
    assert foreground_color(window.buttons_config[0]).name() == "#ffffff"
    assert editor.hex.text() == "#FFFFFF"
    assert not editor.picker.isEnabled()


def test_foreground_dialog_cancel_restores_only_color_and_ignores_late_events(window):
    editor = window.text_editor
    editor.automatic.click()
    original = window.buttons_config[0].foreground
    editor.open_picker()
    dialog = editor.dialog
    dialog.setCurrentColor("#FF0000")
    assert window.buttons_config[0].foreground == "#FF0000"
    editor.text.insertPlainText("Keep me")
    window.set_color(0, "#FFFFFF")
    dialog.reject()
    assert editor.dialog is None
    assert window.buttons_config[0].foreground == original
    assert window.buttons_config[0].text == "Keep me"
    assert window.buttons_config[0].background == "#FFFFFF"
    editor.hex_edited("#123456")
    dialog.currentColorChanged.emit(QColor("#000000"))
    assert window.buttons_config[0].foreground == "#123456"


def test_foreground_dialog_selection_change_and_accept(window):
    editor = window.text_editor
    editor.open_picker()
    dialog = editor.dialog
    dialog.setCurrentColor("#FF0000")
    window.select_key(4)
    assert editor.dialog is None
    assert window.buttons_config[0].foreground is None
    assert editor.automatic.isChecked()
    assert editor.index == 4
    editor.automatic.click()
    editor.open_picker()
    editor.dialog.setCurrentColor("#ABCDEF")
    editor.dialog.accept()
    assert window.buttons_config[4].foreground == "#ABCDEF"
    assert window.buttons_config[0].foreground is None


def test_text_save_failure_does_not_claim_success_from_device_ack(window, monkeypatch):
    original = window.config_path.read_bytes()
    window.text_editor.text.setPlainText("Nicht verlieren")

    def fail(*args):
        raise OSError("disk error")

    with monkeypatch.context() as patch:
        patch.setattr("openloupe.gui.save_config", fail)
        assert not window.persist()
        window.synchronized(window.revision)
        assert "bestätigt" in window.transfer.text()
        assert "fehlgeschlagen" in window.saved.text()
        assert window.dirty
        assert window.config_path.read_bytes() == original
    assert window.persist()
    assert load_config(window.config_path).buttons[0].text == "Nicht verlieren"
