import pytest

from openloupe.held_keys import HeldKeys
from openloupe.keyboard_types import KeyboardError, KeyboardSessionLost


@pytest.fixture
def held(keyboard_backend):
    return HeldKeys(keyboard_backend.send)


def test_keys_are_released_in_reverse_order(held, keyboard_backend):
    held.press(0, ("ControlLeft", "KeyK"))
    held.release(0)
    assert keyboard_backend.sent == [
        ("ControlLeft", True),
        ("KeyK", True),
        ("KeyK", False),
        ("ControlLeft", False),
    ]


def test_shared_key_is_pressed_by_the_first_and_released_by_the_last_button(held, keyboard_backend):
    held.press(0, ("ShiftLeft", "KeyA"))
    held.press(1, ("ShiftLeft", "KeyB"))
    held.release(0)
    assert keyboard_backend.sent == [
        ("ShiftLeft", True),
        ("KeyA", True),
        ("KeyB", True),
        ("KeyA", False),
    ]
    held.release(1)
    assert keyboard_backend.sent[4:] == [("KeyB", False), ("ShiftLeft", False)]


def test_repeated_press_and_unknown_release_change_nothing(held, keyboard_backend):
    held.press(0, ("KeyA",))
    held.press(0, ("KeyB",))
    held.release(5)
    assert keyboard_backend.sent == [("KeyA", True)]


def test_failed_press_releases_only_its_own_keys(held, keyboard_backend):
    held.press(1, ("ShiftLeft",))
    keyboard_backend.failing_keys = {"KeyK"}
    with pytest.raises(KeyboardError, match="KeyK"):
        held.press(0, ("ControlLeft", "ShiftLeft", "KeyK"))
    assert keyboard_backend.sent == [
        ("ShiftLeft", True),
        ("ControlLeft", True),
        ("ControlLeft", False),
    ]


def test_failed_release_still_releases_the_other_keys(held, keyboard_backend):
    held.press(0, ("ControlLeft", "KeyK"))
    keyboard_backend.failing_keys = {"KeyK"}
    with pytest.raises(KeyboardError, match="KeyK"):
        held.release(0)
    assert keyboard_backend.sent[-1] == ("ControlLeft", False)


def test_nothing_is_sent_for_keys_of_a_lost_access(held, keyboard_backend):
    held.press(0, ("KeyA",))
    keyboard_backend.lost = True
    with pytest.raises(KeyboardSessionLost):
        held.release(0)

    held.discard()
    keyboard_backend.lost = False
    held.release_all()
    assert keyboard_backend.sent == [("KeyA", True)]
