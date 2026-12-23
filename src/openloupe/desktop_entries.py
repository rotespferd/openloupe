"""Installed applications on Linux, read from desktop entries.

Implements the needed part of the freedesktop.org Desktop Entry Specification, since
helpers such as gtk-launch or gio are not available on every system.
"""

import os
import re
from dataclasses import dataclass
from pathlib import Path

from .application_types import Application, ApplicationError, LaunchCommand, walk_directories
from .launch_environment import find_program

TERMINAL_LAUNCHER = "xdg-terminal-exec"

_ESCAPES = {"s": " ", "n": "\n", "t": "\t", "r": "\r", "\\": "\\"}
# Single quotes are not part of the specification, but occur and work in common launchers.
_ARGUMENT = re.compile(r"""(?:"(?:[^"\\]|\\.)*"|'[^']*'|\\.|[^\s"'\\])+""", re.DOTALL)
_ARGUMENT_PART = re.compile(r""""((?:[^"\\]|\\.)*)"|'([^']*)'|\\(.)|([^\s"'\\]+)""", re.DOTALL)
_FIELD_CODE = re.compile(r"%(.?)", re.DOTALL)
# Files and URLs, which OpenLoupe never passes, followed by the deprecated codes.
_EMPTY_FIELD_CODES = frozenset("fFuU" + "dDnNvm")


class _InvalidEntry(ValueError):
    pass


@dataclass(frozen=True)
class _DesktopEntry:
    """An entry that describes a startable application."""

    path: Path
    values: dict[str, str]
    name: str
    argv: tuple[str, ...]

    def is_listed(self) -> bool:
        try_exec = self.values.get("TryExec")
        return (
            not self.is_set("NoDisplay")
            and (not try_exec or find_program(try_exec) is not None)
            and self._is_shown_in_current_desktop()
        )

    def is_set(self, key: str) -> bool:
        return self.values.get(key) == "true"

    def _is_shown_in_current_desktop(self) -> bool:
        only_show_in = self.values.get("OnlyShowIn", "").split(";")
        not_show_in = self.values.get("NotShowIn", "").split(";")
        for desktop in filter(None, os.environ.get("XDG_CURRENT_DESKTOP", "").split(":")):
            if desktop in only_show_in:
                return True
            if desktop in not_show_in:
                return False
        return "OnlyShowIn" not in self.values


def installed_applications() -> list[Application]:
    applications = []
    for app_id, path in _entry_paths().items():
        entry = _read_entry(path)
        if entry is not None and entry.is_listed():
            applications.append(Application(app_id, entry.name))
    return applications


def find_application(app_id: str) -> Application | None:
    entry = _find_entry(app_id)
    return None if entry is None else Application(app_id, entry.name)


def launch_command(app_id: str) -> LaunchCommand:
    entry = _find_entry(app_id)
    if entry is None:
        raise ApplicationError(f"Anwendung nicht verfügbar: {app_id}")
    argv = entry.argv
    if entry.is_set("Terminal"):
        if find_program(TERMINAL_LAUNCHER) is None:
            raise ApplicationError(
                f"Anwendung benötigt ein Terminal: {entry.name}. Stattdessen einen Befehl "
                "eingeben, der sie in einem Terminal startet."
            )
        argv = (TERMINAL_LAUNCHER, *argv)
    directory = entry.values.get("Path")
    return LaunchCommand(argv, Path(directory) if directory else None)


def _find_entry(app_id: str) -> _DesktopEntry | None:
    path = _entry_paths().get(app_id)
    return None if path is None else _read_entry(path)


def _entry_paths() -> dict[str, Path]:
    """Map desktop file IDs to files; the first one wins even if it hides the application."""
    paths: dict[str, Path] = {}
    for data_directory in _data_directories():
        root = data_directory / "applications"
        for directory, _, files in walk_directories(root):
            for file in files:
                if file.endswith(".desktop"):
                    path = directory / file
                    paths.setdefault("-".join(path.relative_to(root).parts), path)
    return paths


def _data_directories() -> list[Path]:
    home = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local/share")
    others = os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share"
    # The base directory specification demands to ignore relative paths.
    return [Path(path) for path in (home, *others.split(":")) if os.path.isabs(path)]


def _read_entry(path: Path) -> _DesktopEntry | None:
    """Return None for entries that are defective, deleted, or no applications."""
    try:
        if not path.is_file():
            return None
        values = _parse_values(path.read_text(encoding="utf-8"))
        if values.get("Type") != "Application" or values.get("Hidden") == "true":
            return None
        name = _localized(values, "Name")
        if not name:
            return None
        argv = _parse_exec(values.get("Exec", ""), name, path, values.get("Icon"))
    except (OSError, ValueError):
        return None
    return _DesktopEntry(path, values, name, argv)


def _parse_values(text: str) -> dict[str, str]:
    values = {}
    in_main_group = False
    for line in text.split("\n"):
        line = line.strip()
        if line.startswith("["):
            in_main_group = line == "[Desktop Entry]"
        elif in_main_group and not line.startswith("#"):
            key, separator, value = line.partition("=")
            if separator:
                values[key.rstrip()] = _unescape(value.lstrip())
    return values


def _unescape(value: str) -> str:
    # Unknown sequences stay, because Exec has its own escaping on top of this one.
    return re.sub(r"\\(.)", lambda match: _ESCAPES.get(match[1], match[0]), value)


def _localized(values: dict[str, str], key: str) -> str | None:
    for locale in _message_locales():
        if value := values.get(f"{key}[{locale}]"):
            return value
    return values.get(key)


def _message_locales() -> list[str]:
    """Return the names to look for, from the most to the least specific."""
    variables = ("LC_ALL", "LC_MESSAGES", "LANG")
    locale = next(filter(None, map(os.environ.get, variables)), "")
    match = re.fullmatch(r"([^_.@]+)(_[^.@]+)?(?:\.[^@]*)?(@.+)?", locale)
    if match is None:
        return []
    language, country, modifier = (part or "" for part in match.groups())
    names = (language + country + modifier, language + country, language + modifier, language)
    return list(dict.fromkeys(names))


def _parse_exec(command: str, name: str, path: Path, icon: str | None) -> tuple[str, ...]:
    argv = []
    for argument in _split_arguments(command):
        if argument == "%i":
            argv += ["--icon", icon] if icon else []
            continue
        expanded = _expand_field_codes(argument, name, path)
        # An argument that consisted only of a file placeholder disappears.
        if expanded or not argument:
            argv.append(expanded)
    if not argv or not argv[0]:
        raise _InvalidEntry("Exec names no program")
    return tuple(argv)


def _split_arguments(command: str) -> list[str]:
    if _ARGUMENT.sub("", command).strip():
        raise _InvalidEntry("Exec contains an unclosed quote")
    return [_ARGUMENT_PART.sub(_unquoted, argument[0]) for argument in _ARGUMENT.finditer(command)]


def _unquoted(part: re.Match) -> str:
    double_quoted, single_quoted, escaped, plain = part.groups()
    if double_quoted is not None:
        return re.sub(r'\\(["`$\\])', r"\1", double_quoted)
    return single_quoted or escaped or plain or ""


def _expand_field_codes(argument: str, name: str, path: Path) -> str:
    def expand(match: re.Match) -> str:
        code = match[1]
        if code in _EMPTY_FIELD_CODES or code == "i":
            return ""
        try:
            return {"%": "%", "c": name, "k": str(path)}[code]
        except KeyError as error:
            raise _InvalidEntry(f"Exec contains the unknown field code %{code}") from error

    return _FIELD_CODE.sub(expand, argument)
