import pytest

from openloupe.actions import (
    NoAction,
    OutputAction,
    ProgramAction,
    ScriptAction,
    ShortcutAction,
    action_data,
    is_complete,
    parse_action,
)
from openloupe.errors import ConfigError


@pytest.mark.parametrize(
    "action,data",
    [
        (NoAction(), {"type": "none"}),
        (
            ProgramAction(command='notify "Grüße  Welt"'),
            {"type": "program", "app": None, "command": 'notify "Grüße  Welt"'},
        ),
        (
            ProgramAction(app="org.example.App"),
            {"type": "program", "app": "org.example.App", "command": ""},
        ),
        (
            ScriptAction("/opt/mein skript.py", " --quick "),
            {"type": "script", "path": "/opt/mein skript.py", "arguments": " --quick "},
        ),
        (ScriptAction(), {"type": "script", "path": "", "arguments": ""}),
        (
            OutputAction("/opt/cpu.py", "--kurz", 86400),
            {"type": "output", "path": "/opt/cpu.py", "arguments": "--kurz", "interval": 86400},
        ),
        (OutputAction(), {"type": "output", "path": "", "arguments": "", "interval": 5}),
        (
            ShortcutAction(("ControlLeft", "ShiftLeft", "KeyK"), "hold"),
            {"type": "shortcut", "keys": ("ControlLeft", "ShiftLeft", "KeyK"), "mode": "hold"},
        ),
        (ShortcutAction(), {"type": "shortcut", "keys": (), "mode": "once"}),
    ],
)
def test_every_type_round_trips_with_explicit_type(action, data):
    assert action_data(action) == data
    assert parse_action(data) == action


@pytest.mark.parametrize(
    "data",
    [
        None,
        "none",
        {},
        {"type": None},
        {"type": []},
        {"type": "future"},
        {"type": "none", "command": ""},
        {"type": "program", "command": "true"},
        {"type": "program", "app": None, "command": "true", "interval": 5},
        {"type": "program", "app": None, "command": None},
        {"type": "program", "app": "", "command": ""},
        {"type": "program", "app": 3, "command": ""},
        {"type": "program", "app": "org.example.App", "command": "true"},
        {"type": "script", "path": "/x"},
        {"type": "script", "path": "relative.sh", "arguments": ""},
        {"type": "script", "path": "~/home.sh", "arguments": ""},
        {"type": "script", "path": None, "arguments": ""},
        {"type": "script", "path": "/x", "arguments": ["a"]},
        {"type": "script", "path": "/x", "arguments": "", "interval": 5},
        {"type": "output", "path": "/x", "arguments": ""},
        {"type": "output", "path": "relative.sh", "arguments": "", "interval": 5},
        {"type": "output", "path": "/x", "arguments": "", "interval": 0},
        {"type": "output", "path": "/x", "arguments": "", "interval": 86401},
        {"type": "output", "path": "/x", "arguments": "", "interval": 5.0},
        {"type": "output", "path": "/x", "arguments": "", "interval": True},
        {"type": "output", "path": "/x", "arguments": "", "interval": "5"},
        {"type": "shortcut", "keys": ["KeyA"]},
        {"type": "shortcut", "keys": "KeyA", "mode": "once"},
        {"type": "shortcut", "keys": None, "mode": "once"},
        {"type": "shortcut", "keys": {"KeyA": 1}, "mode": "once"},
        {"type": "shortcut", "keys": ["a"], "mode": "once"},
        {"type": "shortcut", "keys": [30], "mode": "once"},
        {"type": "shortcut", "keys": [["KeyA"]], "mode": "once"},
        {"type": "shortcut", "keys": ["AltLeft", "AltLeft"], "mode": "once"},
        {"type": "shortcut", "keys": ["KeyA", "KeyB"], "mode": "once"},
        {"type": "shortcut", "keys": ["KeyA"], "mode": "toggle"},
        {"type": "shortcut", "keys": ["KeyA"], "mode": None},
    ],
)
def test_invalid_actions_are_rejected(data):
    with pytest.raises(ConfigError):
        parse_action(data)


@pytest.mark.parametrize(
    "action,complete",
    [
        (NoAction(), False),
        (ProgramAction(), False),
        (ProgramAction(command="  "), False),
        (ProgramAction(command="true"), True),
        (ProgramAction(app="org.example.App"), True),
        (ScriptAction(arguments="--quick"), False),
        (ScriptAction("/missing.sh"), True),
        (OutputAction(arguments="--quick", interval=1), False),
        (OutputAction("/missing.sh"), True),
        (ShortcutAction(), False),
        (ShortcutAction(("F13",)), True),
        (ShortcutAction(("AltRight",)), True),
    ],
)
def test_only_actions_with_a_target_are_complete(action, complete):
    assert is_complete(action) is complete


def test_shortcut_keys_are_stored_in_a_fixed_order_with_modifiers_first():
    action = parse_action(
        {"type": "shortcut", "keys": ["KeyK", "ShiftLeft", "ControlLeft"], "mode": "once"}
    )
    assert action.keys == ("ControlLeft", "ShiftLeft", "KeyK")
    assert action == ShortcutAction(("ShiftLeft", "KeyK", "ControlLeft"))
