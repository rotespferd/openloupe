"""The macOS backend with a stand-in for the system; nothing is ever posted."""

import threading

import pytest

from openloupe import keyboard as keyboard_module
from openloupe.keyboard import Access, Keyboard
from openloupe.keyboard_macos import MISSING_MESSAGE, MacBackend, event_flags
from openloupe.keyboard_types import KeyboardError, KeyboardSessionLost

SHIFT, CONTROL, OPTION, COMMAND = 0x20000, 0x40000, 0x80000, 0x100000
NUMERIC_PAD, SECONDARY_FN, NON_COALESCED = 0x200000, 0x800000, 0x100


class FakeQuartz:
    def __init__(self, trusted=True):
        self.trusted = trusted
        self.asked = 0
        self.posted = []

    def is_trusted(self):
        return self.trusted

    def ask_for_trust(self):
        self.asked += 1

    def post_key(self, code, pressed, held):
        self.posted.append((code, pressed, held))


@pytest.fixture
def system():
    return FakeQuartz()


@pytest.fixture
def backend(system):
    return MacBackend(threading.Event(), system)


def test_left_and_right_modifiers_have_their_own_flags():
    left, right = event_flags(0, ["AltLeft"]), event_flags(0, ["AltRight"])
    assert left & OPTION and right & OPTION
    assert left != right
    assert event_flags(0, ["ControlLeft"]) & CONTROL
    assert event_flags(0, ["MetaRight"]) & COMMAND
    assert event_flags(0, ["ShiftRight"]) & SHIFT


def test_several_modifiers_combine_their_flags():
    together = event_flags(0, ["ControlLeft", "AltLeft", "ShiftLeft", "MetaLeft"])
    separate = [event_flags(0, [name]) for name in ("ControlLeft", "AltLeft", "ShiftLeft")]
    assert all(flags & together == flags for flags in separate)
    assert together & (CONTROL | OPTION | SHIFT | COMMAND) == CONTROL | OPTION | SHIFT | COMMAND


def test_flags_of_the_system_stay_but_modifiers_follow_the_held_keys():
    # macOS marks arrow keys and adds the flag of a modifier key it creates an event for.
    created = NUMERIC_PAD | SECONDARY_FN | OPTION | 0x20
    assert event_flags(created, []) == NUMERIC_PAD | SECONDARY_FN | NON_COALESCED
    assert event_flags(created, ["ShiftLeft"]) & OPTION == 0


def test_each_event_carries_the_modifiers_held_at_that_moment(backend, system):
    backend.send("ControlLeft", True)
    backend.send("ShiftRight", True)
    backend.send("KeyK", True)
    backend.send("KeyK", False)
    backend.send("ShiftRight", False)
    backend.send("ControlLeft", False)
    both = frozenset({"ControlLeft", "ShiftRight"})
    assert system.posted == [
        (0x3B, True, frozenset({"ControlLeft"})),
        (0x3C, True, both),
        (0x28, True, both),
        (0x28, False, both),
        (0x3C, False, frozenset({"ControlLeft"})),
        (0x3B, False, frozenset()),
    ]


def test_key_code_zero_is_posted_as_the_key_a(backend, system):
    backend.send("KeyA", True)
    assert system.posted == [(0, True, frozenset())]


def test_key_unknown_to_macos_fails_with_its_name(backend, system):
    with pytest.raises(KeyboardError, match="F21"):
        backend.send("F21", True)
    assert system.posted == []


def test_missing_access_is_only_reported_unless_asking_is_allowed(backend, system):
    system.trusted = False
    with pytest.raises(KeyboardError, match="Bedienungshilfen"):
        backend.open(ask=False)
    assert system.asked == 0
    with pytest.raises(KeyboardError):
        backend.open(ask=True)
    assert system.asked == 1


def test_withdrawn_access_ends_the_session_before_anything_is_posted(backend, system):
    backend.open(ask=False)
    system.trusted = False
    with pytest.raises(KeyboardSessionLost):
        backend.send("KeyA", True)
    with pytest.raises(KeyboardSessionLost):
        backend.process()
    assert system.posted == []


@pytest.fixture
def mac_keyboard(app, system, monkeypatch):
    monkeypatch.setattr(MacBackend, "recheck_interval_s", 0.02)
    monkeypatch.setattr(keyboard_module, "_backend_type", lambda stop: MacBackend(stop, system))
    keyboard = Keyboard()
    yield keyboard
    keyboard.shutdown()


def test_access_granted_later_takes_effect_without_asking_again(mac_keyboard, system, wait_until):
    system.trusted = False
    mac_keyboard.restore_access()
    wait_until(lambda: mac_keyboard.access is Access.MISSING)
    assert mac_keyboard.access_message == MISSING_MESSAGE
    assert system.asked == 0
    system.trusted = True
    wait_until(lambda: mac_keyboard.access is Access.GRANTED)
    mac_keyboard.tap(0, ("AltRight",))
    wait_until(lambda: len(system.posted) == 2)
    assert system.asked == 0


def test_withdrawn_access_is_noticed_and_regained(mac_keyboard, system, wait_until):
    mac_keyboard.request_access()
    wait_until(lambda: mac_keyboard.access is Access.GRANTED)
    system.trusted = False
    wait_until(lambda: mac_keyboard.access is Access.MISSING)
    system.trusted = True
    wait_until(lambda: mac_keyboard.access is Access.GRANTED)
    assert system.asked == 0
