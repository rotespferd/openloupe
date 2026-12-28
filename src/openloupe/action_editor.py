"""Action assignment and test controls for the currently selected touch button."""

import os
from collections.abc import Callable

from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QFileDialog,
    QLabel,
    QLineEdit,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from .actions import (
    ACTION_TYPES,
    MAX_INTERVAL_S,
    MIN_INTERVAL_S,
    Action,
    NoAction,
    OutputAction,
    ProgramAction,
    ScriptAction,
    ShortcutAction,
    is_complete,
)
from .app_picker import ApplicationPickerDialog
from .applications import find_application, installed_applications
from .errors import ConfigError
from .keyboard_layout import layout_labels
from .shortcut_editor import ShortcutFields

INCOMPLETE_HINTS = {
    ProgramAction.type: "Bitte eine Anwendung auswählen oder einen Befehl eingeben.",
    ScriptAction.type: "Bitte ein Skript auswählen.",
    OutputAction.type: "Bitte ein Skript auswählen.",
    ShortcutAction.type: "Bitte mindestens eine Taste auswählen.",
}


class _ActionTypeSelector(QComboBox):
    def wheelEvent(self, event):
        # Scrolling the sidebar must not replace an assigned action.
        event.ignore()


class _IntervalField(QSpinBox):
    def wheelEvent(self, event):
        # Scrolling the sidebar must not change the interval and restart the script.
        event.ignore()


class ButtonActionEditor(QWidget):
    """Publish an action only once its input is finished, never while typing."""

    action_edited = Signal(int, object)
    run_requested = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.index = 0
        self.action: Action = NoAction()
        self.dialog = None
        self._status_text = ""
        self._input_error = ""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel("Aktion:"))
        self.type = _ActionTypeSelector()
        self.type.addItem("Keine", NoAction.type)
        self.type.addItem("Programm starten", ProgramAction.type)
        self.type.addItem("Skript starten", ScriptAction.type)
        self.type.addItem("Skriptausgabe anzeigen", OutputAction.type)
        self.type.addItem("Tastenkürzel ausführen", ShortcutAction.type)
        self.type.setAccessibleName("Aktion der Touchfläche")
        self.type.currentIndexChanged.connect(self._type_changed)
        layout.addWidget(self.type)

        self.app_name = QLabel()
        self.app_name.setTextFormat(Qt.TextFormat.PlainText)
        self.app_name.setWordWrap(True)
        # A long identifier must not widen the sidebar; the tooltip shows it completely.
        policy = self.app_name.sizePolicy()
        policy.setHorizontalPolicy(QSizePolicy.Policy.Ignored)
        self.app_name.setSizePolicy(policy)
        self.choose_app = QPushButton("Anwendung auswählen …")
        self.choose_app.clicked.connect(self.open_app_picker)
        self.command = self._line_edit("Befehl mit Argumenten")
        self.program_fields = self._field_group(
            "Anwendung:", self.app_name, self.choose_app, "Oder Befehl:", self.command
        )
        layout.addWidget(self.program_fields)

        self.path = self._line_edit("Absoluter Pfad der Skriptdatei")
        self.choose = QPushButton("Skript auswählen …")
        self.choose.clicked.connect(self.open_picker)
        self.arguments = self._line_edit("Argumente des Skripts")
        self.script_fields = self._field_group(
            "Skriptdatei:", self.path, self.choose, "Argumente:", self.arguments
        )
        layout.addWidget(self.script_fields)

        self.interval = _IntervalField()
        self.interval.setRange(MIN_INTERVAL_S, MAX_INTERVAL_S)
        self.interval.setSuffix(" s")
        self.interval.setKeyboardTracking(False)
        self.interval.setAccessibleName("Aktualisierungsintervall in Sekunden")
        self.interval.valueChanged.connect(self.commit)
        self.interval_fields = self._field_group("Aktualisieren alle:", self.interval)
        layout.addWidget(self.interval_fields)

        self.shortcut_fields = ShortcutFields()
        self.shortcut_fields.edited.connect(self.commit)
        layout.addWidget(self.shortcut_fields)

        self.run = QPushButton("Jetzt ausführen")
        self.run.clicked.connect(self._run_clicked)
        layout.addWidget(self.run)
        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.show_button(0, self.action, "")

    def show_button(self, index: int, action: Action, status: str):
        self.reject_picker()
        if isinstance(action, ShortcutAction) and not isinstance(self.action, ShortcutAction):
            # Reading the layout each time the fields appear is enough to follow its changes.
            self.shortcut_fields.show_layout(layout_labels())
        self.index = index
        self.action = action
        with QSignalBlocker(self.type):
            self.type.setCurrentIndex(self.type.findData(action.type))
        self.app_name.setText(_application_label(action))
        self.app_name.setToolTip(action.app or "" if isinstance(action, ProgramAction) else "")
        self._fill(self.command, action.command if isinstance(action, ProgramAction) else "")
        uses_script = isinstance(action, ScriptAction | OutputAction)
        script = action if uses_script else ScriptAction()
        self._fill(self.path, script.path)
        self._fill(self.arguments, script.arguments)
        if isinstance(action, OutputAction):
            with QSignalBlocker(self.interval):
                self.interval.setValue(action.interval)
        if isinstance(action, ShortcutAction):
            self.shortcut_fields.show_shortcut(action.keys, action.mode)
        self.program_fields.setVisible(isinstance(action, ProgramAction))
        self.script_fields.setVisible(uses_script)
        self.interval_fields.setVisible(isinstance(action, OutputAction))
        self.shortcut_fields.setVisible(isinstance(action, ShortcutAction))
        self._update_run_button()
        self._input_error = ""
        self.show_status(status)

    def show_status(self, status: str):
        """Update only the result, keeping input that is still being typed."""
        if not status and not is_complete(self.action):
            status = INCOMPLETE_HINTS.get(self.action.type, "")
        self._status_text = status
        self._update_status_label()

    def commit(self) -> bool:
        """Publish pending input; return False if it is invalid and was not accepted."""
        with QSignalBlocker(self.interval):
            self.interval.interpretText()  # Typed digits only count once input is finished.
        with QSignalBlocker(self.shortcut_fields):
            self.shortcut_fields.accept_input()
        try:
            action = self._entered_action()
        except ConfigError as error:
            self._input_error = str(error)
            self._update_status_label()
            return False
        if isinstance(action, ScriptAction | OutputAction):
            self._fill(self.path, action.path)
        self._input_error = ""
        self._update_status_label()
        if action != self.action:
            self.action_edited.emit(self.index, action)
        return True

    def open_app_picker(self):
        app_id = self.action.app if isinstance(self.action, ProgramAction) else None
        # The list is read again each time to include newly installed applications.
        dialog = ApplicationPickerDialog(installed_applications(), app_id, self)
        self._open_dialog(dialog, lambda: self._application_chosen(dialog.selected_id))

    def open_picker(self):
        dialog = QFileDialog(self, "Skript auswählen", os.path.dirname(self.action.path))
        dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
        self._open_dialog(dialog, lambda: self._script_chosen(dialog.selectedFiles()[0]))

    def reject_picker(self):
        if self.dialog is not None:
            self.dialog.reject()

    def _open_dialog(self, dialog: QDialog, publish_choice: Callable[[], None]):
        self.reject_picker()
        dialog.accepted.connect(lambda: self._picker_accepted(dialog, publish_choice))
        dialog.finished.connect(lambda: self._picker_closed(dialog))
        dialog.finished.connect(dialog.deleteLater)
        self.dialog = dialog
        dialog.open()

    def _picker_accepted(self, dialog: QDialog, publish_choice: Callable[[], None]):
        if self.dialog is not dialog:
            return
        # Publishing refreshes this editor, which must not reject the accepted dialog.
        self.dialog = None
        publish_choice()

    def _application_chosen(self, app_id: str):
        # The application also replaces a command that is still being typed.
        self.command.clear()
        action = ProgramAction(app=app_id)
        if action != self.action:
            self.action_edited.emit(self.index, action)

    def _script_chosen(self, path: str):
        self.path.setText(path)
        self.commit()

    def _picker_closed(self, dialog: QDialog):
        if self.dialog is dialog:
            self.dialog = None

    def _entered_action(self) -> Action:
        match self.action:
            case ProgramAction(app=str()) if not self.command.text():
                return self.action
            case ProgramAction():
                return ProgramAction(command=self.command.text())
            case ScriptAction():
                return ScriptAction(self._entered_path(), self.arguments.text())
            case OutputAction():
                return OutputAction(
                    self._entered_path(), self.arguments.text(), self.interval.value()
                )
            case ShortcutAction():
                return ShortcutAction(self.shortcut_fields.keys(), self.shortcut_fields.mode())
            case _:
                return self.action

    def _entered_path(self) -> str:
        return os.path.expanduser(self.path.text())

    def _type_changed(self):
        action_type = ACTION_TYPES[self.type.currentData()]
        self.action_edited.emit(self.index, action_type())

    def _run_clicked(self):
        if self.commit():
            self.run_requested.emit(self.index)

    def _update_run_button(self):
        try:
            startable = is_complete(self._entered_action())
        except ConfigError:
            startable = True  # Clicking explains what is wrong with the input.
        self.run.setEnabled(startable)

    def _update_status_label(self):
        # Results of a refreshing script must not replace what is wrong with the input.
        text = self._input_error or self._status_text
        self.status.setText(text)
        self.status.setVisible(bool(text))

    def _line_edit(self, accessible_name: str) -> QLineEdit:
        field = QLineEdit()
        field.setAccessibleName(accessible_name)
        field.textChanged.connect(self._update_run_button)
        field.editingFinished.connect(self.commit)
        return field

    @staticmethod
    def _fill(field: QLineEdit, text: str):
        # Setting identical text would still move the cursor.
        if field.text() != text:
            with QSignalBlocker(field):
                field.setText(text)

    @staticmethod
    def _field_group(*items: str | QWidget) -> QWidget:
        group = QWidget()
        layout = QVBoxLayout(group)
        layout.setContentsMargins(0, 0, 0, 0)
        for item in items:
            layout.addWidget(QLabel(item) if isinstance(item, str) else item)
        return group


def _application_label(action: Action) -> str:
    if not isinstance(action, ProgramAction) or action.app is None:
        return "Keine ausgewählt"
    application = find_application(action.app)
    return application.name if application else f"{action.app} (nicht installiert)"
