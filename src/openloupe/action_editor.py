"""Action assignment and test controls for the currently selected touch button."""

import os

from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from .actions import ACTION_TYPES, Action, NoAction, ProgramAction, ScriptAction, is_complete
from .errors import ConfigError

INCOMPLETE_HINTS = {
    ProgramAction.type: "Bitte einen Befehl eingeben.",
    ScriptAction.type: "Bitte ein Skript auswählen.",
}


class _ActionTypeSelector(QComboBox):
    def wheelEvent(self, event):
        # Scrolling the sidebar must not replace an assigned action.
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
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel("Aktion:"))
        self.type = _ActionTypeSelector()
        self.type.addItem("Keine", NoAction.type)
        self.type.addItem("Programm starten", ProgramAction.type)
        self.type.addItem("Skript starten", ScriptAction.type)
        self.type.setAccessibleName("Aktion der Touchfläche")
        self.type.currentIndexChanged.connect(self._type_changed)
        layout.addWidget(self.type)

        self.command = self._line_edit("Befehl mit Argumenten")
        self.program_fields = self._field_group("Befehl:", self.command)
        layout.addWidget(self.program_fields)

        self.path = self._line_edit("Absoluter Pfad der Skriptdatei")
        self.choose = QPushButton("Skript auswählen …")
        self.choose.clicked.connect(self.open_picker)
        self.arguments = self._line_edit("Argumente des Skripts")
        self.script_fields = self._field_group(
            "Skriptdatei:", self.path, self.choose, "Argumente:", self.arguments
        )
        layout.addWidget(self.script_fields)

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
        self.index = index
        self.action = action
        with QSignalBlocker(self.type):
            self.type.setCurrentIndex(self.type.findData(action.type))
        self._fill(self.command, action.command if isinstance(action, ProgramAction) else "")
        script = action if isinstance(action, ScriptAction) else ScriptAction()
        self._fill(self.path, script.path)
        self._fill(self.arguments, script.arguments)
        self.program_fields.setVisible(isinstance(action, ProgramAction))
        self.script_fields.setVisible(isinstance(action, ScriptAction))
        self._update_run_button()
        self.show_status(status)

    def show_status(self, status: str):
        """Update only the result, keeping input that is still being typed."""
        if not status and not is_complete(self.action):
            status = INCOMPLETE_HINTS.get(self.action.type, "")
        self._status_text = status
        self._set_status_label(status)

    def commit(self) -> bool:
        """Publish pending input; return False if it is invalid and was not accepted."""
        try:
            action = self._entered_action()
        except ConfigError as error:
            self._set_status_label(str(error))
            return False
        if isinstance(action, ScriptAction):
            self._fill(self.path, action.path)
        self._set_status_label(self._status_text)
        if action != self.action:
            self.action_edited.emit(self.index, action)
        return True

    def open_picker(self):
        self.reject_picker()
        dialog = QFileDialog(self, "Skript auswählen", os.path.dirname(self.action.path))
        dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
        dialog.accepted.connect(lambda: self._script_chosen(dialog))
        dialog.finished.connect(lambda: self._picker_closed(dialog))
        dialog.finished.connect(dialog.deleteLater)
        self.dialog = dialog
        dialog.open()

    def reject_picker(self):
        if self.dialog is not None:
            self.dialog.reject()

    def _script_chosen(self, dialog: QFileDialog):
        if self.dialog is not dialog:
            return
        # Committing refreshes this editor, which must not reject the accepted dialog.
        self.dialog = None
        self.path.setText(dialog.selectedFiles()[0])
        self.commit()

    def _picker_closed(self, dialog: QFileDialog):
        if self.dialog is dialog:
            self.dialog = None

    def _entered_action(self) -> Action:
        match self.action:
            case ProgramAction(app=str()) if not self.command.text():
                return self.action
            case ProgramAction():
                return ProgramAction(command=self.command.text())
            case ScriptAction():
                return ScriptAction(os.path.expanduser(self.path.text()), self.arguments.text())
            case _:
                return self.action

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

    def _set_status_label(self, text: str):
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
