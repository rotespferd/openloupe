import pytest

from openloupe.actions import (
    NoAction,
    ProgramAction,
    ScriptAction,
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
    ],
)
def test_only_actions_with_a_target_are_complete(action, complete):
    assert is_complete(action) is complete
