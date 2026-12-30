"""Read the labels of the active keyboard layout under macOS.

The Text Input Sources and Unicode keyboard layout functions of Carbon are called through
ctypes. They must only be used in the main thread.
"""

import ctypes
from collections.abc import Callable
from contextlib import suppress

from .keys import KEYS, LAYOUT_KEYS, label_from_text

_CARBON = "/System/Library/Frameworks/Carbon.framework/Carbon"
_CORE_FOUNDATION = "/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation"
_KEY_ACTION_DOWN = 0
# A dead key then produces its accent instead of waiting for the next key.
_NO_DEAD_KEYS = 1
_MAX_LENGTH = 4


def layout_labels() -> dict[str, str]:
    """Label letters, digits, and punctuation by key name; empty if the layout is unknown."""
    with suppress(OSError):  # OSError: a framework or function is not available.
        translate = _layout_translator()
        if translate is not None:
            return labels_from(translate)
    return {}


def labels_from(translate: Callable[[int], str]) -> dict[str, str]:
    """Label the layout keys by what their virtual key codes produce without modifiers."""
    labels = {name: label_from_text(translate(KEYS[name].mac_code)) for name in LAYOUT_KEYS}
    return {name: label for name, label in labels.items() if label}


def _layout_translator() -> Callable[[int], str] | None:
    """Return a function that names the text of a key, or None without a Unicode layout."""
    carbon = _load_carbon()
    foundation = ctypes.CDLL(_CORE_FOUNDATION)
    foundation.CFDataGetBytePtr.restype = ctypes.c_void_p
    foundation.CFDataGetBytePtr.argtypes = [ctypes.c_void_p]
    foundation.CFDataGetLength.restype = ctypes.c_long
    foundation.CFDataGetLength.argtypes = [ctypes.c_void_p]
    foundation.CFRelease.argtypes = [ctypes.c_void_p]

    source = carbon.TISCopyCurrentKeyboardLayoutInputSource()
    if not source:
        return None
    try:
        key = ctypes.c_void_p.in_dll(carbon, "kTISPropertyUnicodeKeyLayoutData")
        # Owned by the source, which is released below; the bytes are therefore copied.
        data = carbon.TISGetInputSourceProperty(source, key)
        if not data:
            return None
        layout = ctypes.string_at(
            foundation.CFDataGetBytePtr(data), foundation.CFDataGetLength(data)
        )
    finally:
        foundation.CFRelease(source)
    keyboard_type = carbon.LMGetKbdType()

    def translate(code: int) -> str:
        dead_key_state = ctypes.c_uint32(0)
        length = ctypes.c_ulong(0)
        text = (ctypes.c_uint16 * _MAX_LENGTH)()
        status = carbon.UCKeyTranslate(
            layout,
            code,
            _KEY_ACTION_DOWN,
            0,
            keyboard_type,
            _NO_DEAD_KEYS,
            ctypes.byref(dead_key_state),
            _MAX_LENGTH,
            ctypes.byref(length),
            text,
        )
        if status != 0:
            return ""
        return bytes(text)[: length.value * 2].decode("utf-16-le", "replace")

    return translate


def _load_carbon() -> ctypes.CDLL:
    carbon = ctypes.CDLL(_CARBON)
    pointer = ctypes.c_void_p
    for name, result, arguments in (
        ("TISCopyCurrentKeyboardLayoutInputSource", pointer, []),
        ("TISGetInputSourceProperty", pointer, [pointer, pointer]),
        ("LMGetKbdType", ctypes.c_uint8, []),
        (
            "UCKeyTranslate",
            ctypes.c_int32,
            [
                ctypes.c_char_p,
                ctypes.c_uint16,
                ctypes.c_uint16,
                ctypes.c_uint32,
                ctypes.c_uint32,
                ctypes.c_uint32,
                ctypes.POINTER(ctypes.c_uint32),
                ctypes.c_ulong,
                ctypes.POINTER(ctypes.c_ulong),
                ctypes.POINTER(ctypes.c_uint16),
            ],
        ),
    ):
        function = getattr(carbon, name)
        function.restype = result
        function.argtypes = arguments
    return carbon
