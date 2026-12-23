"""Interpret what a script prints as button content."""

import json
from dataclasses import dataclass

from .config import normalize_color
from .errors import ConfigError

# Far more than a button can show; measuring the text of a runaway script would block the GUI.
MAX_TEXT_LENGTH = 2000


@dataclass(frozen=True)
class ScriptOutput:
    """Displayed text and the colors a script chose; None keeps the configured color."""

    text: str = ""
    background: str | None = None
    foreground: str | None = None
    warnings: tuple[str, ...] = ()


def parse_output(data: bytes) -> ScriptOutput:
    """Read a JSON object as styled content and anything else as literal text."""
    content = data.decode("utf-8", errors="replace").replace("\r\n", "\n").rstrip("\n")
    fields = _json_object(content)
    warnings: list[str] = []
    if fields is None:
        text, background, foreground = content, None, None
    else:
        text = _text(fields, warnings)
        background = _color(fields, "background", warnings)
        foreground = _color(fields, "foreground", warnings)
    if len(text) > MAX_TEXT_LENGTH:
        text = text[:MAX_TEXT_LENGTH]
        warnings.append(f"Ausgabe wurde auf {MAX_TEXT_LENGTH} Zeichen gekürzt.")
    return ScriptOutput(text, background, foreground, tuple(warnings))


def _json_object(content: str) -> dict | None:
    try:
        value = json.loads(content)
    except (ValueError, RecursionError):  # Deeply nested brackets exceed the parser's stack.
        return None
    return value if isinstance(value, dict) else None


def _text(fields: dict, warnings: list[str]) -> str:
    value = fields.get("text", "")
    if not isinstance(value, str):
        warnings.append("„text“ ist keine Zeichenkette und wird ignoriert.")
        return ""
    # JSON escapes can describe half a surrogate pair, which cannot be drawn.
    return value.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")


def _color(fields: dict, name: str, warnings: list[str]) -> str | None:
    if name not in fields:
        return None
    try:
        return normalize_color(fields[name])
    except ConfigError:
        warnings.append(f"„{name}“ ist keine Farbe im Format #RRGGBB und wird ignoriert.")
        return None
