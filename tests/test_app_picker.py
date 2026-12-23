import pytest
from PySide6.QtCore import Qt
from PySide6.QtTest import QTest

from openloupe.actions import NoAction, ProgramAction
from openloupe.app_picker import ApplicationPickerDialog
from openloupe.applications import Application
from openloupe.config import load_config

APPLICATIONS = (
    Application("files.desktop", "Dateien"),
    Application("office-calc.desktop", "Office Calc"),
    Application("office-writer.desktop", "Office Writer"),
)


@pytest.fixture
def dialog(app):
    dialog = ApplicationPickerDialog(APPLICATIONS, None)
    dialog.show()
    app.processEvents()
    yield dialog
    dialog.reject()


@pytest.fixture
def editor(window, add_application):
    """The editor of button 0, set to starting a program, with two installed applications."""
    add_application("one", Name="Eins")
    add_application("two", Name="Zwei")
    window.set_action(0, ProgramAction())
    return window.action_editor


def shown_names(dialog):
    return [dialog.list.item(row).text() for row in range(dialog.list.count())]


def select(dialog, name):
    dialog.list.setCurrentRow(shown_names(dialog).index(name))


def test_search_ignores_case_and_requires_all_words(dialog):
    assert shown_names(dialog) == ["Dateien", "Office Calc", "Office Writer"]
    dialog.search.setText("OFFICE")
    assert shown_names(dialog) == ["Office Calc", "Office Writer"]
    dialog.search.setText("writ off")
    assert shown_names(dialog) == ["Office Writer"]
    assert dialog.empty.isHidden()


def test_missing_matches_are_reported_and_cannot_be_chosen(dialog):
    select(dialog, "Dateien")
    assert dialog.confirm.isEnabled()
    dialog.search.setText("office xyz")
    assert shown_names(dialog) == []
    assert not dialog.empty.isHidden()
    assert not dialog.confirm.isEnabled()
    dialog.search.clear()
    assert dialog.empty.isHidden()
    assert not dialog.confirm.isEnabled()


def test_selection_survives_a_search_that_includes_it(dialog):
    select(dialog, "Office Writer")
    dialog.search.setText("office")
    assert dialog.selected_id == "office-writer.desktop"


def test_enter_confirms_in_the_list_but_not_in_the_search_field(dialog, app):
    select(dialog, "Dateien")
    dialog.search.setFocus()
    QTest.keyClick(dialog.search, Qt.Key.Key_Return)
    assert dialog.isVisible()
    dialog.list.setFocus()
    QTest.keyClick(dialog.list, Qt.Key.Key_Return)
    assert dialog.result() == dialog.DialogCode.Accepted
    assert dialog.selected_id == "files.desktop"


def test_chosen_application_is_shown_saved_and_preselected(window, editor):
    assert editor.app_name.text() == "Keine ausgewählt"
    assert not editor.run.isEnabled()
    editor.choose_app.click()
    assert shown_names(editor.dialog) == ["Eins", "Zwei"]
    select(editor.dialog, "Zwei")
    assert window.actions[0] == ProgramAction()
    editor.dialog.confirm.click()
    assert window.actions[0] == ProgramAction(app="two.desktop")
    assert editor.app_name.text() == "Zwei"
    assert editor.run.isEnabled()
    assert editor.dialog is None
    editor.choose_app.click()
    assert editor.dialog.selected_id == "two.desktop"
    window.close()
    assert load_config(window.config_path).actions[0] == ProgramAction(app="two.desktop")


def test_cancel_and_button_change_keep_the_assignment(window, editor):
    window.set_action(0, ProgramAction(app="one.desktop"))
    editor.choose_app.click()
    select(editor.dialog, "Zwei")
    editor.dialog.cancel.click()
    assert editor.dialog is None
    editor.choose_app.click()
    select(editor.dialog, "Zwei")
    window.select_key(1)
    assert editor.dialog is None
    assert window.actions[:2] == (ProgramAction(app="one.desktop"), NoAction())


def test_application_and_command_replace_each_other(window, editor):
    editor.command.setText("befehl")
    editor.commit()
    editor.choose_app.click()
    select(editor.dialog, "Eins")
    editor.dialog.confirm.click()
    assert window.actions[0] == ProgramAction(app="one.desktop")
    assert editor.command.text() == ""
    editor.command.setText("befehl")
    editor.commit()
    assert window.actions[0] == ProgramAction(command="befehl")
    assert editor.app_name.text() == "Keine ausgewählt"


def test_choosing_the_same_application_discards_a_half_typed_command(window, editor):
    window.set_action(0, ProgramAction(app="one.desktop"))
    editor.command.setText("halb getippt")
    editor.choose_app.click()
    editor.dialog.confirm.click()
    assert editor.command.text() == ""
    assert editor.commit()
    assert window.actions[0] == ProgramAction(app="one.desktop")


def test_uninstalled_application_stays_assigned_with_a_hint(window, editor, add_application):
    window.set_action(0, ProgramAction(app="three.desktop"))
    assert editor.app_name.text() == "three.desktop (nicht installiert)"
    assert editor.commit()
    assert window.actions[0] == ProgramAction(app="three.desktop")
    add_application("three", Name="Drei")
    window.select_key(1)
    window.select_key(0)
    assert editor.app_name.text() == "Drei"


def test_list_is_read_again_at_every_opening(editor, add_application):
    editor.choose_app.click()
    editor.dialog.reject()
    add_application("three", Name="Drei")
    editor.choose_app.click()
    assert shown_names(editor.dialog) == ["Drei", "Eins", "Zwei"]


def test_long_identifier_does_not_widen_the_sidebar(window, editor, app):
    window.show()
    window.set_action(0, ProgramAction(app="org.example." + "sehrlangername" * 5 + ".desktop"))
    app.processEvents()
    assert editor.width() <= window.sidebar.width()
