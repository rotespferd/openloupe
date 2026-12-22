import argparse
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox

from .config import ConfigError, default_config_path, load_config
from .gui import MainWindow


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Button-Gestaltung und Aktionen für das Loupedeck Live S"
    )
    parser.add_argument("--config", type=Path, help="Alternativer Pfad zur JSON-Konfiguration")
    args = parser.parse_args()
    app = QApplication([sys.argv[0]])
    app.setApplicationName("OpenLoupe")
    app.setOrganizationName("OpenLoupe")
    path = (args.config or default_config_path()).expanduser().resolve()
    try:
        configuration = load_config(path)
    except (OSError, ConfigError) as error:
        QMessageBox.critical(
            None,
            "Konfiguration konnte nicht geladen werden",
            f"{error}\n\nDie vorhandene Datei wurde nicht verändert.",
        )
        return 1
    window = MainWindow(path, configuration)
    window.show()
    return app.exec()
