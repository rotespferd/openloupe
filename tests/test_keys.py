from openloupe.keys import KEYS, MODIFIERS, key_label, shortcut_label


def test_keys_are_distinguishable_by_code_and_label():
    assert len({key.linux_code for key in KEYS.values()}) == len(KEYS)
    assert len({key.label for key in KEYS.values()}) == len(KEYS)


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


def test_labels_name_the_side_of_modifiers():
    assert key_label("AltRight", {}) == "Alt rechts"
    assert shortcut_label(("ControlLeft", "KeyK"), {}) == "Strg links + K"
    assert shortcut_label((), {}) == ""


def test_labels_of_the_layout_replace_those_of_a_us_keyboard():
    layout = {"KeyZ": "Y"}
    assert key_label("KeyZ", layout) == "Y"
    assert shortcut_label(("ControlLeft", "KeyZ"), layout) == "Strg links + Y"
    assert key_label("KeyA", layout) == "A"
