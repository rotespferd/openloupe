"""Typed button actions and their JSON representation."""

import os
from dataclasses import asdict, dataclass, fields
from typing import ClassVar

from .errors import ConfigError


@dataclass(frozen=True)
class NoAction:
    type: ClassVar[str] = "none"


@dataclass(frozen=True)
class ProgramAction:
    """Start either an installed application by its identifier or a free command."""

    type: ClassVar[str] = "program"
    app: str | None = None
    command: str = ""

    def __post_init__(self):
        if self.app is not None and (not isinstance(self.app, str) or not self.app):
            raise ConfigError("Die Anwendungskennung muss null oder eine Zeichenkette sein.")
        _require_text(self.command, "Der Befehl")
        if self.app is not None and self.command:
            raise ConfigError("Anwendung und Befehl dürfen nicht beide angegeben sein.")


@dataclass(frozen=True)
class ScriptAction:
    type: ClassVar[str] = "script"
    path: str = ""
    arguments: str = ""

    def __post_init__(self):
        _require_text(self.path, "Der Skriptpfad")
        _require_text(self.arguments, "Die Skriptargumente")
        if self.path and not os.path.isabs(self.path):
            raise ConfigError("Der Skriptpfad muss absolut sein.")


Action = NoAction | ProgramAction | ScriptAction

# The only place where loading and saving learn about a new action type.
ACTION_TYPES: dict[str, type[Action]] = {
    action_type.type: action_type for action_type in (NoAction, ProgramAction, ScriptAction)
}


def parse_action(value: object) -> Action:
    if not isinstance(value, dict) or not isinstance(value.get("type"), str):
        raise ConfigError("Jede Aktion muss ein Objekt mit einem Typ sein.")
    settings = dict(value)
    name = settings.pop("type")
    action_type = ACTION_TYPES.get(name)
    if action_type is None:
        raise ConfigError(f"Unbekannter Aktionstyp: {name}")
    if set(settings) != {field.name for field in fields(action_type)}:
        raise ConfigError(f"Unbekannte oder fehlende Felder für den Aktionstyp {name}.")
    return action_type(**settings)


def action_data(action: Action) -> dict[str, object]:
    return {"type": action.type, **asdict(action)}


def is_complete(action: Action) -> bool:
    """Tell whether the action names something that can be started."""
    match action:
        case ProgramAction():
            return action.app is not None or bool(action.command.strip())
        case ScriptAction():
            return bool(action.path)
        case _:
            return False


def _require_text(value: object, label: str) -> None:
    if not isinstance(value, str):
        raise ConfigError(f"{label} muss eine Zeichenkette sein.")
