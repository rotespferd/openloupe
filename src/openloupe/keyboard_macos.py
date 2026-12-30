"""Press keys under macOS by posting keyboard events, which needs the accessibility access.

Events go to the HID event tap, where programs like Hex listen for their shortcuts and
would miss events posted further along. Such programs compare key codes and modifier
flags, so every event carries the flags of all modifiers held at that moment.
"""

import ctypes
import functools
import operator
import threading
from collections.abc import Iterable

from .keyboard_types import KeyboardError, KeyboardSessionLost
from .keys import KEYS, MODIFIERS

MISSING_MESSAGE = (
    "OpenLoupe darf keine Tasten auslösen. Unter Systemeinstellungen → "
    "Datenschutz & Sicherheit → Bedienungshilfen erlauben."
)
POST_FAILED_MESSAGE = "Die Taste ließ sich nicht auslösen."

# Device-independent flags (CGEventTypes.h) together with the device-dependent bits that
# tell left from right (NX_DEVICE*KEYMASK in IOKit/hidsystem/IOLLEvent.h).
_SHIFT, _CONTROL, _OPTION, _COMMAND = 0x20000, 0x40000, 0x80000, 0x100000
_MODIFIER_FLAGS = {
    "ControlLeft": _CONTROL | 0x1,
    "ControlRight": _CONTROL | 0x2000,
    "ShiftLeft": _SHIFT | 0x2,
    "ShiftRight": _SHIFT | 0x4,
    "AltLeft": _OPTION | 0x20,
    "AltRight": _OPTION | 0x40,
    "MetaLeft": _COMMAND | 0x8,
    "MetaRight": _COMMAND | 0x10,
}
_ALL_MODIFIER_FLAGS = functools.reduce(operator.or_, _MODIFIER_FLAGS.values())
# Set on every event that comes from a real keyboard.
_NON_COALESCED = 0x100


def event_flags(created: int, held: Iterable[str]) -> int:
    """Replace the modifier flags of a new event by those of the held modifiers.

    Other flags, such as those macOS sets for function and arrow keys, stay.
    """
    flags = created & ~_ALL_MODIFIER_FLAGS | _NON_COALESCED
    for name in held:
        flags |= _MODIFIER_FLAGS[name]
    return flags


class MacBackend:
    """See KeyboardBackend for the interface; system stands in for macOS in tests."""

    # Granting the access in the system settings tells OpenLoupe nothing.
    recheck_interval_s = 1.0

    def __init__(self, stop: threading.Event, system: "Quartz | None" = None):
        self._system = system or Quartz()
        self._held_modifiers: set[str] = set()

    def open(self, ask: bool) -> None:
        if self._system.is_trusted():
            return
        if ask:
            self._system.ask_for_trust()
        raise KeyboardError(MISSING_MESSAGE)

    def send(self, key: str, pressed: bool) -> None:
        code = KEYS[key].mac_code
        if code is None:
            raise KeyboardError(f"Die Taste „{KEYS[key].label}“ gibt es unter macOS nicht.")
        # Events without access are dropped without notice.
        if not self._system.is_trusted():
            raise KeyboardSessionLost(MISSING_MESSAGE)
        if key in MODIFIERS:
            if pressed:
                self._held_modifiers.add(key)
            else:
                self._held_modifiers.discard(key)
        self._system.post_key(code, pressed, frozenset(self._held_modifiers))

    def process(self) -> None:
        if not self._system.is_trusted():
            raise KeyboardSessionLost(MISSING_MESSAGE)

    def close(self) -> None:
        self._held_modifiers.clear()


class Quartz:
    """The few functions of macOS needed to post key events, called through ctypes."""

    _APPLICATION_SERVICES = (
        "/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices"
    )
    _CORE_FOUNDATION = "/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation"
    _HID_EVENT_TAP = 0

    def __init__(self):
        pointer = ctypes.c_void_p
        self._services = services = ctypes.CDLL(self._APPLICATION_SERVICES)
        self._foundation = foundation = ctypes.CDLL(self._CORE_FOUNDATION)
        for library, name, result, arguments in (
            (services, "AXIsProcessTrusted", ctypes.c_bool, []),
            (services, "AXIsProcessTrustedWithOptions", ctypes.c_bool, [pointer]),
            (
                services,
                "CGEventCreateKeyboardEvent",
                pointer,
                [pointer, ctypes.c_uint16, ctypes.c_bool],
            ),
            (services, "CGEventGetFlags", ctypes.c_uint64, [pointer]),
            (services, "CGEventSetFlags", None, [pointer, ctypes.c_uint64]),
            (services, "CGEventPost", None, [ctypes.c_uint32, pointer]),
            (
                foundation,
                "CFDictionaryCreate",
                pointer,
                [pointer, pointer, pointer, ctypes.c_long, pointer, pointer],
            ),
            (foundation, "CFRelease", None, [pointer]),
        ):
            function = getattr(library, name)
            function.restype = result
            function.argtypes = arguments

    def is_trusted(self) -> bool:
        """Tell whether OpenLoupe may post events now; the answer follows later changes."""
        return self._services.AXIsProcessTrusted()

    def ask_for_trust(self) -> None:
        """Show the hint of the system that leads to the accessibility settings."""
        pointer = ctypes.c_void_p
        prompt = pointer.in_dll(self._services, "kAXTrustedCheckOptionPrompt").value
        true = pointer.in_dll(self._foundation, "kCFBooleanTrue").value
        options = self._foundation.CFDictionaryCreate(
            None,
            (pointer * 1)(prompt),
            (pointer * 1)(true),
            1,
            self._address("kCFTypeDictionaryKeyCallBacks"),
            self._address("kCFTypeDictionaryValueCallBacks"),
        )
        if not options:
            return
        try:
            self._services.AXIsProcessTrustedWithOptions(options)
        finally:
            self._foundation.CFRelease(options)

    def _address(self, name: str) -> int:
        """Locate a structure that Core Foundation exports, rather than read its content."""
        return ctypes.addressof(ctypes.c_char.in_dll(self._foundation, name))

    def post_key(self, code: int, pressed: bool, held: frozenset[str]) -> None:
        """Post one key event that carries the flags of the held modifiers."""
        event = self._services.CGEventCreateKeyboardEvent(None, code, pressed)
        if not event:
            raise KeyboardError(POST_FAILED_MESSAGE)
        try:
            flags = event_flags(self._services.CGEventGetFlags(event), held)
            self._services.CGEventSetFlags(event, flags)
            self._services.CGEventPost(self._HID_EVENT_TAP, event)
        finally:
            self._foundation.CFRelease(event)
