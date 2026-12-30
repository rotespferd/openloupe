"""Name keys the way they are labelled on the user's own keyboard."""

import ctypes
import sys
from contextlib import suppress

from . import keyboard_layout_macos
from .keys import KEYS, LAYOUT_KEYS, label_from_text
from .wayland_keymap import KeymapError, compositor_keymap

_ON_MAC = sys.platform == "darwin"

# Provided by Qt's Wayland plugin, which has already loaded it under this name.
_XKB_LIBRARY = "libxkbcommon.so.0"
_CONTEXT_NO_DEFAULT_INCLUDES = 1  # The compositor sends complete keymaps.
_KEYMAP_FORMAT_TEXT_V1 = 1

# Dead keys, by XKB key symbol, produce no text on their own but are labelled with their accent.
_DEAD_KEYS = {
    0xFE50: "`",
    0xFE51: "´",
    0xFE52: "^",
    0xFE53: "~",
    0xFE54: "¯",
    0xFE55: "˘",
    0xFE56: "˙",
    0xFE57: "¨",
    0xFE58: "°",
    0xFE59: "˝",
    0xFE5A: "ˇ",
    0xFE5B: "¸",
    0xFE5C: "˛",
}


def layout_labels() -> dict[str, str]:
    """Label letters, digits, and punctuation by key name; empty if the layout is unknown.

    Under Wayland, this may wait for the compositor for up to a second. Under macOS, it must
    run in the main thread.
    """
    if _ON_MAC:
        return keyboard_layout_macos.layout_labels()
    with suppress(KeymapError, OSError):  # OSError: the library is not available.
        return keymap_labels(compositor_keymap())
    return {}


def keymap_labels(keymap: bytes) -> dict[str, str]:
    """Label the keys by what the first layout of an XKB keymap produces without modifiers."""
    xkb = _load_xkb()
    context = xkb.xkb_context_new(_CONTEXT_NO_DEFAULT_INCLUDES)
    compiled = xkb.xkb_keymap_new_from_string(context, keymap, _KEYMAP_FORMAT_TEXT_V1, 0)
    state = xkb.xkb_state_new(compiled) if compiled else None
    try:
        if not state:
            raise KeymapError("The keymap is invalid")
        labels = {name: _label(xkb, state, KEYS[name].xkb_code) for name in LAYOUT_KEYS}
        return {name: label for name, label in labels.items() if label}
    finally:
        # All of these accept a null pointer.
        xkb.xkb_state_unref(state)
        xkb.xkb_keymap_unref(compiled)
        xkb.xkb_context_unref(context)


def _label(xkb: ctypes.CDLL, state: int, code: int) -> str:
    if accent := _DEAD_KEYS.get(xkb.xkb_state_key_get_one_sym(state, code)):
        return accent
    buffer = ctypes.create_string_buffer(16)
    xkb.xkb_state_key_get_utf8(state, code, buffer, len(buffer))
    return label_from_text(buffer.value.decode("utf-8", "replace"))


def _load_xkb() -> ctypes.CDLL:
    xkb = ctypes.CDLL(_XKB_LIBRARY)
    pointer, number = ctypes.c_void_p, ctypes.c_uint32
    for name, result, arguments in (
        ("xkb_context_new", pointer, [ctypes.c_int]),
        ("xkb_context_unref", None, [pointer]),
        (
            "xkb_keymap_new_from_string",
            pointer,
            [pointer, ctypes.c_char_p, ctypes.c_int, ctypes.c_int],
        ),
        ("xkb_keymap_unref", None, [pointer]),
        ("xkb_state_new", pointer, [pointer]),
        ("xkb_state_unref", None, [pointer]),
        ("xkb_state_key_get_one_sym", number, [pointer, number]),
        (
            "xkb_state_key_get_utf8",
            ctypes.c_int,
            [pointer, number, ctypes.c_char_p, ctypes.c_size_t],
        ),
    ):
        function = getattr(xkb, name)
        function.restype = result
        function.argtypes = arguments
    return xkb
