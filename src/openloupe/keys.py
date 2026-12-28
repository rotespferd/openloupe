"""All assignable keys.

Names follow KeyboardEvent.code (https://www.w3.org/TR/uievents-code/) and describe the
position on the keyboard, not the character. Labels show what a US keyboard has there
unless the labels of the user's layout are given.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Key:
    name: str
    linux_code: int  # evdev, see linux/input-event-codes.h
    label: str
    group: str

    @property
    def xkb_code(self) -> int:
        """The number under which Wayland and X11 clients see the key."""
        return self.linux_code + 8


_MODIFIER_GROUP = "Modifier"
_LAYOUT_GROUPS = ("Buchstaben", "Ziffern", "Satzzeichen")

# The order within the table is the order in which a shortcut is stored and pressed.
_GROUPS: dict[str, tuple[tuple[str, int, str], ...]] = {
    _MODIFIER_GROUP: (
        ("ControlLeft", 29, "Strg links"),
        ("ControlRight", 97, "Strg rechts"),
        ("ShiftLeft", 42, "Umschalt links"),
        ("ShiftRight", 54, "Umschalt rechts"),
        ("AltLeft", 56, "Alt links"),
        ("AltRight", 100, "Alt rechts"),
        ("MetaLeft", 125, "Meta links"),
        ("MetaRight", 126, "Meta rechts"),
    ),
    "Buchstaben": (
        ("KeyA", 30, "A"),
        ("KeyB", 48, "B"),
        ("KeyC", 46, "C"),
        ("KeyD", 32, "D"),
        ("KeyE", 18, "E"),
        ("KeyF", 33, "F"),
        ("KeyG", 34, "G"),
        ("KeyH", 35, "H"),
        ("KeyI", 23, "I"),
        ("KeyJ", 36, "J"),
        ("KeyK", 37, "K"),
        ("KeyL", 38, "L"),
        ("KeyM", 50, "M"),
        ("KeyN", 49, "N"),
        ("KeyO", 24, "O"),
        ("KeyP", 25, "P"),
        ("KeyQ", 16, "Q"),
        ("KeyR", 19, "R"),
        ("KeyS", 31, "S"),
        ("KeyT", 20, "T"),
        ("KeyU", 22, "U"),
        ("KeyV", 47, "V"),
        ("KeyW", 17, "W"),
        ("KeyX", 45, "X"),
        ("KeyY", 21, "Y"),
        ("KeyZ", 44, "Z"),
    ),
    "Ziffern": (
        ("Digit1", 2, "1"),
        ("Digit2", 3, "2"),
        ("Digit3", 4, "3"),
        ("Digit4", 5, "4"),
        ("Digit5", 6, "5"),
        ("Digit6", 7, "6"),
        ("Digit7", 8, "7"),
        ("Digit8", 9, "8"),
        ("Digit9", 10, "9"),
        ("Digit0", 11, "0"),
    ),
    "Satzzeichen": (
        ("Backquote", 41, "`"),
        ("Minus", 12, "-"),
        ("Equal", 13, "="),
        ("BracketLeft", 26, "["),
        ("BracketRight", 27, "]"),
        ("Backslash", 43, "\\"),
        ("Semicolon", 39, ";"),
        ("Quote", 40, "'"),
        ("Comma", 51, ","),
        ("Period", 52, "."),
        ("Slash", 53, "/"),
        # Missing on US keyboards; the label is what most ISO keyboards show.
        ("IntlBackslash", 86, "< >"),
    ),
    "Funktionstasten": (
        ("F1", 59, "F1"),
        ("F2", 60, "F2"),
        ("F3", 61, "F3"),
        ("F4", 62, "F4"),
        ("F5", 63, "F5"),
        ("F6", 64, "F6"),
        ("F7", 65, "F7"),
        ("F8", 66, "F8"),
        ("F9", 67, "F9"),
        ("F10", 68, "F10"),
        ("F11", 87, "F11"),
        ("F12", 88, "F12"),
        ("F13", 183, "F13"),
        ("F14", 184, "F14"),
        ("F15", 185, "F15"),
        ("F16", 186, "F16"),
        ("F17", 187, "F17"),
        ("F18", 188, "F18"),
        ("F19", 189, "F19"),
        ("F20", 190, "F20"),
        ("F21", 191, "F21"),
        ("F22", 192, "F22"),
        ("F23", 193, "F23"),
        ("F24", 194, "F24"),
    ),
    "Navigation und Bearbeitung": (
        ("Escape", 1, "Escape"),
        ("Tab", 15, "Tab"),
        ("Enter", 28, "Eingabe"),
        ("Space", 57, "Leertaste"),
        ("Backspace", 14, "Rücktaste"),
        ("Delete", 111, "Entf"),
        ("Insert", 110, "Einfg"),
        ("Home", 102, "Pos1"),
        ("End", 107, "Ende"),
        ("PageUp", 104, "Bild auf"),
        ("PageDown", 109, "Bild ab"),
        ("ArrowUp", 103, "Pfeil oben"),
        ("ArrowDown", 108, "Pfeil unten"),
        ("ArrowLeft", 105, "Pfeil links"),
        ("ArrowRight", 106, "Pfeil rechts"),
        ("CapsLock", 58, "Feststelltaste"),
        ("PrintScreen", 99, "Druck"),
        ("ScrollLock", 70, "Rollen"),
        ("Pause", 119, "Pause"),
        ("ContextMenu", 127, "Menü"),
    ),
    "Ziffernblock": (
        ("Numpad0", 82, "Num 0"),
        ("Numpad1", 79, "Num 1"),
        ("Numpad2", 80, "Num 2"),
        ("Numpad3", 81, "Num 3"),
        ("Numpad4", 75, "Num 4"),
        ("Numpad5", 76, "Num 5"),
        ("Numpad6", 77, "Num 6"),
        ("Numpad7", 71, "Num 7"),
        ("Numpad8", 72, "Num 8"),
        ("Numpad9", 73, "Num 9"),
        ("NumpadDecimal", 83, "Num ,"),
        ("NumpadAdd", 78, "Num +"),
        ("NumpadSubtract", 74, "Num -"),
        ("NumpadMultiply", 55, "Num *"),
        ("NumpadDivide", 98, "Num /"),
        ("NumpadEqual", 117, "Num ="),
        ("NumpadEnter", 96, "Num Eingabe"),
        ("NumLock", 69, "Num-Taste"),
    ),
    "Medien": (
        ("MediaPlayPause", 164, "Wiedergabe/Pause"),
        ("MediaStop", 166, "Medien-Stopp"),
        ("MediaTrackPrevious", 165, "Vorheriger Titel"),
        ("MediaTrackNext", 163, "Nächster Titel"),
        ("AudioVolumeMute", 113, "Stumm"),
        ("AudioVolumeDown", 114, "Leiser"),
        ("AudioVolumeUp", 115, "Lauter"),
    ),
}

KEYS: dict[str, Key] = {
    name: Key(name, linux_code, label, group)
    for group, keys in _GROUPS.items()
    for name, linux_code, label in keys
}
MODIFIERS: tuple[str, ...] = tuple(
    key.name for key in KEYS.values() if key.group == _MODIFIER_GROUP
)
# Keys whose labels depend on the keyboard layout.
LAYOUT_KEYS: tuple[str, ...] = tuple(
    key.name for key in KEYS.values() if key.group in _LAYOUT_GROUPS
)
_ORDER = {name: position for position, name in enumerate(KEYS)}


def in_table_order(names: Iterable[str]) -> tuple[str, ...]:
    """Sort key names so that modifiers come before the key they modify."""
    return tuple(sorted(names, key=_ORDER.__getitem__))


def key_label(name: str, layout: Mapping[str, str]) -> str:
    """Name a key; layout maps key names to their labels on the user's keyboard."""
    return layout.get(name, KEYS[name].label)


def shortcut_label(names: Iterable[str], layout: Mapping[str, str]) -> str:
    return " + ".join(key_label(name, layout) for name in names)
