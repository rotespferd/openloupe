"""Validated, versioned JSON configuration with atomic replacement."""

import json
import os
import re
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Literal

from platformdirs import user_config_path

from .actions import Action, NoAction, action_data, parse_action
from .errors import ConfigError

KEY_COUNT = 15
DEFAULT_COLORS = ("#202020",) * KEY_COUNT


@dataclass(frozen=True)
class ButtonAppearance:
    background: str = "#202020"
    text: str = ""
    icon: str | None = None
    foreground: str | None = None
    text_position: Literal["above", "below"] = "below"


DEFAULT_BUTTONS = (ButtonAppearance(),) * KEY_COUNT


def normalize_color(value: str) -> str:
    if not isinstance(value, str) or not re.fullmatch(r"#[0-9a-fA-F]{6}", value):
        raise ConfigError("Farben müssen das Format #RRGGBB haben.")
    return value.upper()


def validate_colors(colors: object) -> tuple[str, ...]:
    if not isinstance(colors, (list, tuple)) or len(colors) != KEY_COUNT:
        raise ConfigError("Die Konfiguration muss genau 15 Farben enthalten.")
    return tuple(normalize_color(color) for color in colors)


def validate_buttons(value: object) -> tuple[ButtonAppearance, ...]:
    if not isinstance(value, (list, tuple)) or len(value) != KEY_COUNT:
        raise ConfigError("Die Konfiguration muss genau 15 Buttons enthalten.")
    buttons = []
    fields = {"background", "text", "icon", "foreground", "text_position"}
    for item in value:
        if isinstance(item, ButtonAppearance):
            item = asdict(item)
        if not isinstance(item, dict) or set(item) != fields:
            raise ConfigError("Jeder Button muss genau die fünf Gestaltungsfelder enthalten.")
        if not isinstance(item["text"], str):
            raise ConfigError("Button-Text muss eine Zeichenkette sein.")
        icon = item["icon"]
        if icon is not None and (
            not isinstance(icon, str)
            or not re.fullmatch(r"(?:phosphor|simple-icons):[a-z0-9-]+", icon)
        ):
            raise ConfigError("Ungültige Icon-Kennung.")
        if item["text_position"] not in ("above", "below"):
            raise ConfigError("Die Textposition muss above oder below sein.")
        buttons.append(
            ButtonAppearance(
                background=normalize_color(item["background"]),
                text=item["text"],
                icon=icon,
                foreground=(
                    normalize_color(item["foreground"]) if item["foreground"] is not None else None
                ),
                text_position=item["text_position"],
            )
        )
    return tuple(buttons)


def validate_actions(value: object) -> tuple[Action, ...]:
    if not isinstance(value, (list, tuple)) or len(value) != KEY_COUNT:
        raise ConfigError("Die Konfiguration muss genau 15 Aktionen enthalten.")
    if not all(isinstance(action, Action) for action in value):
        raise ConfigError("Ungültige Button-Aktion.")
    return tuple(value)


@dataclass(frozen=True)
class Configuration:
    """The complete desired state; appearance and action of a button share its index."""

    buttons: tuple[ButtonAppearance, ...]
    actions: tuple[Action, ...]
    vibration: bool = True

    def __post_init__(self):
        object.__setattr__(self, "buttons", validate_buttons(self.buttons))
        object.__setattr__(self, "actions", validate_actions(self.actions))
        if not isinstance(self.vibration, bool):
            raise ConfigError("Die Vibrationseinstellung muss true oder false sein.")


DEFAULT_ACTIONS = (NoAction(),) * KEY_COUNT
DEFAULT_CONFIGURATION = Configuration(DEFAULT_BUTTONS, DEFAULT_ACTIONS)


def default_config_path() -> Path:
    return user_config_path("openloupe", appauthor=False) / "config.json"


def load_config(path: Path) -> Configuration:
    try:
        content = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return DEFAULT_CONFIGURATION
    except UnicodeError as error:
        raise ConfigError(f"{path}: Die Konfiguration muss UTF-8-kodiert sein.") from error
    try:
        data = json.loads(content)
        if not isinstance(data, dict) or type(data.get("version")) is not int:
            raise ConfigError("Ungültiges Konfigurationsformat.")
        if data["version"] not in (1, 2, 3) or data.get("device") != "loupedeck-live-s":
            raise ConfigError("Unbekannte Konfigurationsversion oder unbekanntes Gerät.")
        if data["version"] == 1:
            return _import_v1(data)
        if data["version"] == 2:
            return _import_v2(data)
        return _parse_v3(data)
    except (ValueError, TypeError) as error:
        raise ConfigError(f"{path}: {error}") from error


def _import_v1(data: dict) -> Configuration:
    colors = validate_colors(data.get("colors"))
    return Configuration(
        tuple(ButtonAppearance(background=color) for color in colors), DEFAULT_ACTIONS
    )


def _import_v2(data: dict) -> Configuration:
    _require_fields(data, {"version", "device", "buttons"})
    return Configuration(validate_buttons(data["buttons"]), DEFAULT_ACTIONS)


def _parse_v3(data: dict) -> Configuration:
    _require_fields(data, {"version", "device", "vibration", "buttons"})
    entries = data["buttons"]
    if not isinstance(entries, list) or not all(
        isinstance(entry, dict) and "action" in entry for entry in entries
    ):
        raise ConfigError("Jeder Button muss Gestaltung und Aktion enthalten.")
    return Configuration(
        buttons=validate_buttons(
            [{key: value for key, value in entry.items() if key != "action"} for entry in entries]
        ),
        actions=tuple(parse_action(entry["action"]) for entry in entries),
        vibration=data["vibration"],
    )


def _require_fields(data: dict, names: set[str]) -> None:
    if set(data) != names:
        raise ConfigError("Unbekannte oder fehlende Konfigurationsfelder.")


def save_config(path: Path, configuration: Configuration) -> None:
    data = {
        "version": 3,
        "device": "loupedeck-live-s",
        "vibration": configuration.vibration,
        "buttons": [
            {**asdict(button), "action": action_data(action)}
            for button, action in zip(configuration.buttons, configuration.actions, strict=True)
        ],
    }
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
