import pytest

from openloupe.keys import KEYS, MODIFIERS, key_label, keys_for, shortcut_label


@pytest.mark.parametrize("platform", ["linux", "darwin"])
def test_keys_are_distinguishable_by_code_and_label(platform):
    keys = keys_for(platform).values()
    assert len({key.linux_code for key in keys}) == len(keys)
    mac_codes = [key.mac_code for key in keys if key.mac_code is not None]
    assert len(set(mac_codes)) == len(mac_codes)
    assert len({key.label for key in keys}) == len(keys)


def test_key_code_zero_is_a_key_under_macos():
    assert KEYS["KeyA"].mac_code == 0
    assert keys_for("darwin")["KeyA"].available


def test_modifiers_distinguish_left_and_right():
    assert MODIFIERS == (
        "ControlLeft",
        "ControlRight",
        "ShiftLeft",
        "ShiftRight",
        "AltLeft",
        "AltRight",
        "MetaLeft",
        "MetaRight",
    )


def test_all_function_keys_are_assignable():
    assert {f"F{number}" for number in range(1, 25)} <= set(KEYS)


def test_only_keys_known_to_macos_are_available_there():
    mac = keys_for("darwin")
    assert mac["F20"].available
    assert not any(mac[f"F{number}"].available for number in range(21, 25))
    assert all(key.available for key in keys_for("linux").values())
    assert all(mac[name].available for name in MODIFIERS)


def test_modifiers_are_named_like_on_the_keyboard():
    linux, mac = keys_for("linux"), keys_for("darwin")
    assert linux["AltRight"].label == "Alt rechts"
    assert linux["MetaLeft"].label == "Meta links"
    assert mac["AltRight"].label == "Option rechts"
    assert mac["MetaLeft"].label == "Command links"
    assert mac["ControlLeft"].label == "Control links"
    assert mac["ShiftRight"].label == "Umschalt rechts"


def test_labels_name_the_side_of_modifiers(linux_labels):
    assert key_label("AltRight", {}) == "Alt rechts"
    assert shortcut_label(("ControlLeft", "KeyK"), {}) == "Strg links + K"
    assert shortcut_label((), {}) == ""


def test_labels_of_the_layout_replace_those_of_a_us_keyboard(linux_labels):
    layout = {"KeyZ": "Y"}
    assert key_label("KeyZ", layout) == "Y"
    assert shortcut_label(("ControlLeft", "KeyZ"), layout) == "Strg links + Y"
    assert key_label("KeyA", layout) == "A"
