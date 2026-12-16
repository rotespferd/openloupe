"""Validated, versioned JSON configuration with atomic replacement."""

import json
import os
import re
import tempfile
from pathlib import Path

from platformdirs import user_config_path

KEY_COUNT = 15
DEFAULT_COLORS = ("#202020",) * KEY_COUNT


class ConfigError(ValueError):
    pass


def normalize_color(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ConfigError("Farben müssen das Format #RRGGBB haben.")
    return value.upper()


def validate_colors(colors: object) -> tuple[str, ...]:
    if not isinstance(colors, (list, tuple)) or len(colors) != KEY_COUNT:
        raise ConfigError("Die Konfiguration muss genau 15 Farben enthalten.")
    return tuple(normalize_color(color) for color in colors)


def default_config_path() -> Path:
    return user_config_path("openloupe", appauthor=False) / "config.json"


def load_config(path: Path) -> tuple[str, ...]:
    try:
        content = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return DEFAULT_COLORS
    except UnicodeError as error:
        raise ConfigError(f"{path}: Die Konfiguration muss UTF-8-kodiert sein.") from error
    try:
        data = json.loads(content)
        if not isinstance(data, dict) or type(data.get("version")) is not int:
            raise ConfigError("Ungültiges Konfigurationsformat.")
        if data["version"] != 1 or data.get("device") != "loupedeck-live-s":
            raise ConfigError("Unbekannte Konfigurationsversion oder unbekanntes Gerät.")
        return validate_colors(data.get("colors"))
    except (ValueError, TypeError) as error:
        raise ConfigError(f"{path}: {error}") from error


def save_config(path: Path, colors: tuple[str, ...]) -> None:
    data = {"version": 1, "device": "loupedeck-live-s", "colors": validate_colors(colors)}
    path.parent.mkdir(parents=True, exist_ok=True)
    # A sibling temporary file keeps os.replace atomic on the same filesystem.
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, prefix=".config-", delete=False
        ) as stream:
            temporary = Path(stream.name)
            json.dump(data, stream, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
