"""Native Qt widgets; shared touch content and separate control silhouettes."""

from dataclasses import replace
from pathlib import Path

from PySide6.QtCore import QSignalBlocker, Qt, QTimer, QUrl
from PySide6.QtGui import QColor, QDesktopServices
from PySide6.QtWidgets import (
    QCheckBox,
    QColorDialog,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from .action_controller import ActionController
from .action_editor import ButtonActionEditor
from .actions import Action, OutputAction
from .config import (
    KEY_COUNT,
    ButtonAppearance,
    ConfigError,
    Configuration,
    normalize_color,
    save_config,
    validate_buttons,
)
from .deck import ControlPlaceholder, DeckGridLayout, TouchButton
from .device import DeviceWorker
from .icon_editor import ButtonIconEditor
from .icons import IconCatalog
from .rendering import RenderedButton, render_button
from .text_editor import ButtonTextEditor


class MainWindow(QMainWindow):
    def __init__(self, config_path: Path, configuration: Configuration):
        super().__init__()
        self.config_path = config_path
        self.buttons_config = configuration.buttons
        self.icon_catalog = IconCatalog()
        self.rendered = tuple(
            render_button(button, self.icon_catalog.svg(button.icon))
            for button in self.buttons_config
        )
        self.action_controller = ActionController(
            configuration.actions, configuration.vibration, self
        )
        displayed = tuple(self._displayed_button(index) for index in range(KEY_COUNT))
        self.tiles = tuple(button.rgb565 for button in displayed)
        self.action_controller.display_changed.connect(self.refresh_display)
        self.action_controller.status_changed.connect(self.show_action_status)
        self.selected = 0
        self.revision = 0
        # Feedback also raises the revision, but only edits are reported as transferred.
        self.edited_revision = 0
        self.dirty = not config_path.exists()
        self.dialog = None
        self.setWindowTitle("OpenLoupe")
        self.resize(1050, 630)

        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)
        title = QLabel("Loupedeck Live S")
        font = title.font()
        font.setPointSize(font.pointSize() + 6)
        font.setBold(True)
        title.setFont(font)
        layout.addWidget(title)
        self.connection = QLabel("Suche nach Loupedeck Live S …")
        self.connection.setWordWrap(True)
        self.connection.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.connection)

        content = QHBoxLayout()
        layout.addLayout(content, 1)
        deck = QGroupBox("Touchfläche auswählen")
        grid = DeckGridLayout(deck)
        grid.setContentsMargins(16, 20, 16, 16)
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(10)
        grid.addWidget(ControlPlaceholder(True, "Drehregler oben links"), 0, 0)
        grid.addWidget(ControlPlaceholder(True, "Drehregler Mitte links"), 1, 0)
        grid.addWidget(ControlPlaceholder(False, "Taste links"), 2, 0)
        self.buttons = []
        for index, rendered in enumerate(displayed):
            button = TouchButton(index)
            button.set_content(rendered)
            button.clicked.connect(lambda checked=False, i=index: self.select_key(i))
            grid.addWidget(button, index // 5, index % 5 + 1)
            self.buttons.append(button)
        for row in range(3):
            grid.addWidget(ControlPlaceholder(False, f"Taste rechts {row + 1}"), row, 6)
            grid.setRowStretch(row, 1)
        for col in range(1, 6):
            grid.setColumnStretch(col, 1)
        content.addWidget(deck, 1)

        self.sidebar = QGroupBox("Aktion und Gestaltung")
        # The width must not depend on which settings the selected action hides.
        self.sidebar.setFixedWidth(250)
        content.addWidget(self.sidebar)
        sidebar_layout = QVBoxLayout(self.sidebar)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        sidebar_layout.addWidget(scroll)
        controls = QWidget()
        scroll.setWidget(controls)
        editor = QVBoxLayout(controls)
        self.selection = QLabel("Touchfläche 1")
        editor.addWidget(self.selection)
        self.action_editor = ButtonActionEditor()
        self.action_editor.action_edited.connect(self.set_action)
        self.action_editor.run_requested.connect(self.action_controller.execute)
        keyboard = self.action_controller.keyboard
        self.action_editor.shortcut_fields.access_requested.connect(keyboard.request_access)
        keyboard.access_changed.connect(self.show_keyboard_access)
        self.show_keyboard_access()
        self.action_editor.show_button(0, self.actions[0], "")
        editor.addWidget(self.action_editor)
        editor.addWidget(QLabel("Hintergrundfarbe (HEX):"))
        self.hex = QLineEdit(self.colors[0])
        self.hex.setMaxLength(7)
        self.hex.setMaximumWidth(110)
        self.hex.setAccessibleName("Farbe als HEX-Wert #RRGGBB")
        self.hex.textEdited.connect(self.hex_edited)
        self.hex.editingFinished.connect(self.finish_hex)
        editor.addWidget(self.hex)
        picker = QPushButton("Farbe wählen …")
        picker.clicked.connect(lambda: self.open_picker(self.selected))
        editor.addWidget(picker)
        self.text_editor = ButtonTextEditor()
        self.text_editor.text_edited.connect(
            lambda index, text: self.set_button(
                index, replace(self.buttons_config[index], text=text)
            )
        )
        self.text_editor.foreground_edited.connect(
            lambda index, color: self.set_button(
                index, replace(self.buttons_config[index], foreground=color)
            )
        )
        editor.addWidget(self.text_editor)
        self.text_editor.show_button(0, self.buttons_config[0], self.rendered[0].text_overflow)
        self.icon_editor = ButtonIconEditor(self.icon_catalog)
        self.icon_editor.icon_edited.connect(
            lambda index, icon: self.set_button(
                index, replace(self.buttons_config[index], icon=icon)
            )
        )
        self.icon_editor.position_edited.connect(
            lambda index, position: self.set_button(
                index, replace(self.buttons_config[index], text_position=position)
            )
        )
        editor.addWidget(self.icon_editor)
        self.icon_editor.show_button(0, self.buttons_config[0], self.rendered[0])
        self._show_applicable_design(0)
        editor.addStretch()
        self.buttons[0].setChecked(True)

        self.saved = QLabel()
        self.saved.setWordWrap(True)
        layout.addWidget(self.saved)
        self.transfer = QLabel("Übertragung ausstehend · erfolgt beim Verbinden")
        layout.addWidget(self.transfer)
        footer = QHBoxLayout()
        hint = QLabel("Drehregler und runde Tasten sind in diesem Prototyp ohne Funktion.")
        hint.setWordWrap(True)
        footer.addWidget(hint, 1)
        self.vibration = QCheckBox("Vibration beim Antippen")
        self.vibration.setChecked(self.action_controller.vibration)
        self.vibration.toggled.connect(self.set_vibration)
        footer.addWidget(self.vibration)
        folder = QPushButton("Config-Ordner öffnen")
        folder.setToolTip(str(config_path))
        folder.clicked.connect(self.open_config_folder)
        footer.addWidget(folder)
        layout.addLayout(footer)

        self.save_timer = QTimer(self)
        self.save_timer.setSingleShot(True)
        self.save_timer.setInterval(150)
        self.save_timer.timeout.connect(self.persist)
        self.worker = DeviceWorker(self.tiles, self)
        self.worker.status_changed.connect(self.device_status)
        self.worker.synchronized.connect(self.synchronized)
        self.worker.touched.connect(self.action_controller.touch)
        self.worker.released.connect(self.action_controller.release)
        self.action_controller.vibration_requested.connect(self.worker.request_vibration)
        self.worker.start()
        self.action_controller.start()
        self.persist()

    def select_key(self, index: int):
        self.action_editor.commit()
        if index != self.selected and self.dialog is not None:
            self.dialog.reject()
        self.selected = index
        for i, button in enumerate(self.buttons):
            button.setChecked(i == index)
        self.selection.setText(f"Touchfläche {index + 1}")
        with QSignalBlocker(self.hex):
            self.hex.setText(self.colors[index])
        self.text_editor.show_button(
            index, self.buttons_config[index], self.rendered[index].text_overflow
        )
        self.icon_editor.show_button(index, self.buttons_config[index], self.rendered[index])
        self.action_editor.show_button(index, self.actions[index], self._action_status(index))
        self._show_applicable_design(index)

    def _show_applicable_design(self, index: int):
        """Hide fixed text and icon while a script provides the content; both stay saved."""
        fixed_content = not isinstance(self.actions[index], OutputAction)
        if not fixed_content:
            self.icon_editor.reject_picker()
        self.icon_editor.setVisible(fixed_content)
        self.text_editor.set_text_visible(fixed_content)

    def open_picker(self, index: int):
        self.select_key(index)
        if self.dialog is not None:
            self.dialog.reject()
        dialog = QColorDialog(QColor(self.colors[index]), self)
        dialog.setWindowTitle(f"Farbe für Touchfläche {index + 1}")
        dialog.setOption(QColorDialog.ColorDialogOption.ShowAlphaChannel, False)
        original = self.colors[index]
        dialog.currentColorChanged.connect(
            lambda color: self.set_color(index, color.name()) if self.dialog is dialog else None
        )
        # Live previews also update JSON. Cancel restores the starting color.
        dialog.rejected.connect(
            lambda: self.set_color(index, original) if self.dialog is dialog else None
        )
        dialog.finished.connect(lambda: dialog.deleteLater())
        dialog.finished.connect(lambda: self.picker_closed(dialog))
        self.dialog = dialog
        dialog.open()

    def picker_closed(self, dialog):
        if self.dialog is dialog:
            self.dialog = None

    def hex_edited(self, text: str):
        try:
            color = normalize_color(text)
        except ConfigError:
            return  # Do not send partially typed values to the device.
        self.set_color(self.selected, color, update_hex=False)

    def finish_hex(self):
        self.hex.setText(self.colors[self.selected])

    def set_color(self, index: int, color: str, update_hex: bool = True):
        self.set_button(
            index,
            replace(self.buttons_config[index], background=normalize_color(color)),
            update_hex=update_hex,
        )

    @property
    def actions(self) -> tuple[Action, ...]:
        return self.action_controller.actions

    @property
    def colors(self) -> tuple[str, ...]:
        return tuple(button.background for button in self.buttons_config)

    def set_button(self, index: int, appearance: ButtonAppearance, update_hex: bool = True):
        buttons = list(self.buttons_config)
        buttons[index] = appearance
        updated = validate_buttons(buttons)
        if updated == self.buttons_config:
            return
        rendered = render_button(updated[index], self.icon_catalog.svg(updated[index].icon))
        self.buttons_config = updated
        self.rendered = self.rendered[:index] + (rendered,) + self.rendered[index + 1 :]
        color = updated[index].background
        if index == self.selected:
            if update_hex:
                self.hex.setText(color)
            self.text_editor.show_button(index, updated[index], rendered.text_overflow)
            self.icon_editor.show_button(index, updated[index], rendered)
        self.transfer.setText("Übertragung ausstehend · erfolgt bei bestehender Verbindung sofort")
        self.refresh_display(index)
        self.edited_revision = self.revision
        self.schedule_save()

    def refresh_display(self, index: int):
        """Show the saved appearance or what its action displays, without saving anything."""
        displayed = self._displayed_button(index)
        self.buttons[index].set_content(displayed)
        self.tiles = self.tiles[:index] + (displayed.rgb565,) + self.tiles[index + 1 :]
        self.revision += 1
        self.worker.set_tiles(self.tiles, self.revision)
        self.show_action_status(index)  # Depends on whether the displayed output fits.

    def _displayed_button(self, index: int) -> RenderedButton:
        configured = self.buttons_config[index]
        appearance = self.action_controller.displayed_appearance(index, configured)
        highlighted = self.action_controller.highlighted(index)
        if appearance == configured and not highlighted:
            return self.rendered[index]
        return render_button(
            appearance, self.icon_catalog.svg(appearance.icon), highlighted=highlighted
        )

    def set_action(self, index: int, action: Action):
        if action == self.actions[index]:
            return
        self.action_controller.set_action(index, action)
        if index == self.selected:
            self.action_editor.show_button(index, action, self._action_status(index))
            self._show_applicable_design(index)
        self.schedule_save()

    def show_action_status(self, index: int):
        if index == self.selected:
            self.action_editor.show_status(self._action_status(index))

    def show_keyboard_access(self):
        keyboard = self.action_controller.keyboard
        self.action_editor.shortcut_fields.show_access(keyboard.access, keyboard.access_message)

    def _action_status(self, index: int) -> str:
        status = self.action_controller.status(index)
        if isinstance(self.actions[index], OutputAction) and (
            self.buttons[index].rendered.text_overflow
        ):
            status += (
                "\nAusgabe wird unvollständig angezeigt: Auch die kleinste Schrift passt nicht."
            )
        return status

    def set_vibration(self, enabled: bool):
        self.action_controller.vibration = enabled
        self.schedule_save()

    def schedule_save(self):
        self.dirty = True
        self.saved.setText("Speichere Konfiguration …")
        self.save_timer.start()

    def persist(self) -> bool:
        try:
            if self.dirty:
                save_config(
                    self.config_path,
                    Configuration(
                        self.buttons_config, self.actions, self.action_controller.vibration
                    ),
                )
            self.dirty = False
            self.saved.setText("Konfiguration lokal gespeichert")
            self.saved.setToolTip(str(self.config_path))
            return True
        except OSError as error:
            self.saved.setText(f"Speichern fehlgeschlagen: {error}")
            return False

    def synchronized(self, revision: int):
        if revision >= self.edited_revision:
            self.transfer.setText("Gestaltung aller Touchflächen vom Gerät bestätigt")

    def device_status(self, message: str):
        self.connection.setText(message)
        if not message.startswith("Verbunden"):
            self.transfer.setText("Übertragung ausstehend · erfolgt beim Verbinden")

    def open_config_folder(self):
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.config_path.parent)))

    def closeEvent(self, event):
        self.action_editor.commit()
        self.action_editor.reject_picker()
        self.icon_editor.reject_picker()
        self.text_editor.reject_picker()
        if self.dialog is not None:
            self.dialog.reject()
        self.save_timer.stop()
        if not self.persist():
            QMessageBox.warning(
                self,
                "Konfiguration nicht gespeichert",
                "Die Konfiguration konnte nicht gespeichert werden. "
                "Bitte den Speicherpfad und die Zugriffsrechte prüfen.",
            )
            event.ignore()
            return
        self.action_controller.shutdown()
        self.worker.stop()
        # Serial reads are bounded and observe the stop event. Never destroy a running QThread.
        self.worker.wait()
        event.accept()
