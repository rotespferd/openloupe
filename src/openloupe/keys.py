"""All assignable keys.

Names follow KeyboardEvent.code (https://www.w3.org/TR/uievents-code/) and describe the
position on the keyboard, not the character. Labels show what a US keyboard has there
unless the labels of the user's layout are given.
"""

import sys
from collections.abc import Iterable, Mapping
from dataclasses import dataclass


@dataclass(frozen=True)
class Key:
    name: str
    linux_code: int  # evdev, see linux/input-event-codes.h
    # Virtual key code (kVK_* in HIToolbox/Events.h); None where macOS lacks the key.
    mac_code: int | None
    label: str
    group: str
    # Whether the running platform knows the key. Stored shortcuts may still contain others.
    available: bool

    @property
    def xkb_code(self) -> int:
        """The number under which Wayland and X11 clients see the key."""
        return self.linux_code + 8


_MODIFIER_GROUP = "Modifier"
_LAYOUT_GROUPS = ("Buchstaben", "Ziffern", "Satzzeichen")

# The order within the table is the order in which a shortcut is stored and pressed.
# Media keys reach macOS as system events, not as key codes, and are missing there.
_GROUPS: dict[str, tuple[tuple[str, int, int | None, str], ...]] = {
    _MODIFIER_GROUP: (
        ("ControlLeft", 29, 0x3B, "Strg links"),
        ("ControlRight", 97, 0x3E, "Strg rechts"),
        ("ShiftLeft", 42, 0x38, "Umschalt links"),
        ("ShiftRight", 54, 0x3C, "Umschalt rechts"),
        ("AltLeft", 56, 0x3A, "Alt links"),
        ("AltRight", 100, 0x3D, "Alt rechts"),
        ("MetaLeft", 125, 0x37, "Meta links"),
        ("MetaRight", 126, 0x36, "Meta rechts"),
    ),
    "Buchstaben": (
        ("KeyA", 30, 0x00, "A"),
        ("KeyB", 48, 0x0B, "B"),
        ("KeyC", 46, 0x08, "C"),
        ("KeyD", 32, 0x02, "D"),
        ("KeyE", 18, 0x0E, "E"),
        ("KeyF", 33, 0x03, "F"),
        ("KeyG", 34, 0x05, "G"),
        ("KeyH", 35, 0x04, "H"),
        ("KeyI", 23, 0x22, "I"),
        ("KeyJ", 36, 0x26, "J"),
        ("KeyK", 37, 0x28, "K"),
        ("KeyL", 38, 0x25, "L"),
        ("KeyM", 50, 0x2E, "M"),
        ("KeyN", 49, 0x2D, "N"),
        ("KeyO", 24, 0x1F, "O"),
        ("KeyP", 25, 0x23, "P"),
        ("KeyQ", 16, 0x0C, "Q"),
        ("KeyR", 19, 0x0F, "R"),
        ("KeyS", 31, 0x01, "S"),
        ("KeyT", 20, 0x11, "T"),
        ("KeyU", 22, 0x20, "U"),
        ("KeyV", 47, 0x09, "V"),
        ("KeyW", 17, 0x0D, "W"),
        ("KeyX", 45, 0x07, "X"),
        ("KeyY", 21, 0x10, "Y"),
        ("KeyZ", 44, 0x06, "Z"),
    ),
    "Ziffern": (
        ("Digit1", 2, 0x12, "1"),
        ("Digit2", 3, 0x13, "2"),
        ("Digit3", 4, 0x14, "3"),
        ("Digit4", 5, 0x15, "4"),
        ("Digit5", 6, 0x17, "5"),
        ("Digit6", 7, 0x16, "6"),
        ("Digit7", 8, 0x1A, "7"),
        ("Digit8", 9, 0x1C, "8"),
        ("Digit9", 10, 0x19, "9"),
        ("Digit0", 11, 0x1D, "0"),
    ),
    "Satzzeichen": (
        ("Backquote", 41, 0x32, "`"),
        ("Minus", 12, 0x1B, "-"),
        ("Equal", 13, 0x18, "="),
        ("BracketLeft", 26, 0x21, "["),
        ("BracketRight", 27, 0x1E, "]"),
        ("Backslash", 43, 0x2A, "\\"),
        ("Semicolon", 39, 0x29, ";"),
        ("Quote", 40, 0x27, "'"),
        ("Comma", 51, 0x2B, ","),
        ("Period", 52, 0x2F, "."),
        ("Slash", 53, 0x2C, "/"),
        # Missing on US keyboards; the label is what most ISO keyboards show.
        ("IntlBackslash", 86, 0x0A, "< >"),
    ),
    "Funktionstasten": (
        ("F1", 59, 0x7A, "F1"),
        ("F2", 60, 0x78, "F2"),
        ("F3", 61, 0x63, "F3"),
        ("F4", 62, 0x76, "F4"),
        ("F5", 63, 0x60, "F5"),
        ("F6", 64, 0x61, "F6"),
        ("F7", 65, 0x62, "F7"),
        ("F8", 66, 0x64, "F8"),
        ("F9", 67, 0x65, "F9"),
        ("F10", 68, 0x6D, "F10"),
        ("F11", 87, 0x67, "F11"),
        ("F12", 88, 0x6F, "F12"),
        ("F13", 183, 0x69, "F13"),
        ("F14", 184, 0x6B, "F14"),
        ("F15", 185, 0x71, "F15"),
        ("F16", 186, 0x6A, "F16"),
        ("F17", 187, 0x40, "F17"),
        ("F18", 188, 0x4F, "F18"),
        ("F19", 189, 0x50, "F19"),
        ("F20", 190, 0x5A, "F20"),
        ("F21", 191, None, "F21"),
        ("F22", 192, None, "F22"),
        ("F23", 193, None, "F23"),
        ("F24", 194, None, "F24"),
    ),
    "Navigation und Bearbeitung": (
        ("Escape", 1, 0x35, "Escape"),
        ("Tab", 15, 0x30, "Tab"),
        ("Enter", 28, 0x24, "Eingabe"),
        ("Space", 57, 0x31, "Leertaste"),
        ("Backspace", 14, 0x33, "Rücktaste"),
        ("Delete", 111, 0x75, "Entf"),
        ("Insert", 110, 0x72, "Einfg"),
        ("Home", 102, 0x73, "Pos1"),
        ("End", 107, 0x77, "Ende"),
        ("PageUp", 104, 0x74, "Bild auf"),
        ("PageDown", 109, 0x79, "Bild ab"),
        ("ArrowUp", 103, 0x7E, "Pfeil oben"),
        ("ArrowDown", 108, 0x7D, "Pfeil unten"),
        ("ArrowLeft", 105, 0x7B, "Pfeil links"),
        ("ArrowRight", 106, 0x7C, "Pfeil rechts"),
        ("CapsLock", 58, 0x39, "Feststelltaste"),
        ("PrintScreen", 99, None, "Druck"),
        ("ScrollLock", 70, None, "Rollen"),
        ("Pause", 119, None, "Pause"),
        ("ContextMenu", 127, 0x6E, "Menü"),
    ),
    "Ziffernblock": (
        ("Numpad0", 82, 0x52, "Num 0"),
        ("Numpad1", 79, 0x53, "Num 1"),
        ("Numpad2", 80, 0x54, "Num 2"),
        ("Numpad3", 81, 0x55, "Num 3"),
        ("Numpad4", 75, 0x56, "Num 4"),
        ("Numpad5", 76, 0x57, "Num 5"),
        ("Numpad6", 77, 0x58, "Num 6"),
        ("Numpad7", 71, 0x59, "Num 7"),
        ("Numpad8", 72, 0x5B, "Num 8"),
        ("Numpad9", 73, 0x5C, "Num 9"),
        ("NumpadDecimal", 83, 0x41, "Num ,"),
        ("NumpadAdd", 78, 0x45, "Num +"),
        ("NumpadSubtract", 74, 0x4E, "Num -"),
        ("NumpadMultiply", 55, 0x43, "Num *"),
        ("NumpadDivide", 98, 0x4B, "Num /"),
        ("NumpadEqual", 117, 0x51, "Num ="),
        ("NumpadEnter", 96, 0x4C, "Num Eingabe"),
        ("NumLock", 69, 0x47, "Num-Taste"),
    ),
    "Medien": (
        ("MediaPlayPause", 164, None, "Wiedergabe/Pause"),
        ("MediaStop", 166, None, "Medien-Stopp"),
        ("MediaTrackPrevious", 165, None, "Vorheriger Titel"),
        ("MediaTrackNext", 163, None, "Nächster Titel"),
        ("AudioVolumeMute", 113, None, "Stumm"),
        ("AudioVolumeDown", 114, None, "Leiser"),
        ("AudioVolumeUp", 115, None, "Lauter"),
    ),
}

# Modifiers are labelled as on a Mac keyboard; "Umschalt" stays.
_MAC_MODIFIER_NAMES = {"Strg": "Control", "Alt": "Option", "Meta": "Command"}


def keys_for(platform: str) -> dict[str, Key]:
    """All keys with their labels and availability on a platform named like sys.platform."""
    on_mac = platform == "darwin"
    keys = {}
    for group, rows in _GROUPS.items():
        for name, linux_code, mac_code, label in rows:
            if on_mac and group == _MODIFIER_GROUP:
                modifier, side = label.split(" ")
                label = f"{_MAC_MODIFIER_NAMES.get(modifier, modifier)} {side}"
            available = mac_code is not None if on_mac else True
            keys[name] = Key(name, linux_code, mac_code, label, group, available)
    return keys


KEYS: dict[str, Key] = keys_for(sys.platform)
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


def label_from_text(text: str) -> str:
    """Label a key by the text it produces; empty if that is invisible."""
    if not text.isprintable() or text.isspace():
        return ""
    # "ß" has no single capital letter in Python and is labelled as is.
    return text.upper() if len(text.upper()) == len(text) else text


def shortcut_label(names: Iterable[str], layout: Mapping[str, str]) -> str:
    return " + ".join(key_label(name, layout) for name in names)
