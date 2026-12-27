import json
from dataclasses import asdict, replace

import pytest

from openloupe.actions import (
    NoAction,
    OutputAction,
    ProgramAction,
    ScriptAction,
    ShortcutAction,
    action_data,
)
from openloupe.config import (
    DEFAULT_ACTIONS,
    DEFAULT_BUTTONS,
    DEFAULT_COLORS,
    DEFAULT_CONFIGURATION,
    ConfigError,
    Configuration,
    load_config,
    save_config,
)


def with_buttons(buttons):
    return replace(DEFAULT_CONFIGURATION, buttons=buttons)


def v3_document():
    return {
        "version": 3,
        "device": "loupedeck-live-s",
        "vibration": True,
        "buttons": [
            {**asdict(DEFAULT_BUTTONS[0]), "action": action_data(NoAction())} for _ in range(15)
        ],
    }


def test_missing_file_and_round_trip(tmp_path):
    path = tmp_path / "nested" / "config.json"
    assert load_config(path) == DEFAULT_CONFIGURATION
    colors = (replace(DEFAULT_BUTTONS[0], background="#abcdef"),) + DEFAULT_BUTTONS[1:]
    save_config(path, with_buttons(colors))
    assert (
        load_config(path).buttons
        == (replace(DEFAULT_BUTTONS[0], background="#ABCDEF"),) + DEFAULT_BUTTONS[1:]
    )
    assert json.loads(path.read_text())["version"] == 3
    assert list(path.parent.iterdir()) == [path]


@pytest.mark.parametrize(
    "data",
    [
        "not json",
        "[]",
        '{"version": true}',
        json.dumps({"version": 2, "device": "loupedeck-live-s", "colors": DEFAULT_COLORS}),
        json.dumps({"version": 1, "device": "other", "colors": DEFAULT_COLORS}),
        json.dumps({"version": 1, "device": "loupedeck-live-s", "colors": ["#FFFFFF"]}),
        json.dumps({"version": 1, "device": "loupedeck-live-s", "colors": ["red"] * 15}),
    ],
)
def test_invalid_config_is_preserved(tmp_path, data):
    path = tmp_path / "config.json"
    path.write_text(data)
    with pytest.raises(ConfigError):
        load_config(path)
    assert path.read_text() == data


def test_failed_replace_preserves_previous_file(tmp_path, monkeypatch):
    path = tmp_path / "config.json"
    save_config(path, DEFAULT_CONFIGURATION)
    original = path.read_bytes()

    def fail(*args):
        raise OSError("disk error")

    monkeypatch.setattr("openloupe.atomic_file.os.replace", fail)
    with pytest.raises(OSError):
        save_config(path, with_buttons((replace(DEFAULT_BUTTONS[0], background="#FFFFFF"),) * 15))
    assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [path]


def test_round_trip_preserves_all_appearance_fields(tmp_path):
    path = tmp_path / "config.json"
    button = replace(
        DEFAULT_BUTTONS[0],
        background="#abcdef",
        text="  Grüße\n世界  ",
        icon="simple-icons:missing-brand",
        foreground="#123abc",
        text_position="above",
    )
    save_config(path, with_buttons((button,) * 15))
    assert (
        load_config(path).buttons
        == (replace(button, background="#ABCDEF", foreground="#123ABC"),) * 15
    )


def test_v1_import_keeps_positions_and_never_writes(tmp_path):
    path = tmp_path / "config.json"
    colors = [f"#{index:06X}" for index in range(15)]
    path.write_text(json.dumps({"version": 1, "device": "loupedeck-live-s", "colors": colors}))
    original = path.read_bytes()
    configuration = load_config(path)
    buttons = configuration.buttons
    assert configuration.actions == DEFAULT_ACTIONS
    assert configuration.vibration is True
    assert [button.background for button in buttons] == colors
    assert all(replace(button, background="#202020") == DEFAULT_BUTTONS[0] for button in buttons)
    assert path.read_bytes() == original


@pytest.mark.parametrize(
    "field,value",
    [
        ("background", None),
        ("background", "red"),
        ("text", 3),
        ("text", None),
        ("icon", "phosphor:"),
        ("icon", "other:home"),
        ("icon", "phosphor:Home"),
        ("icon", "/tmp/image.svg"),
        ("icon", True),
        ("foreground", "white"),
        ("foreground", 1),
        ("text_position", "left"),
        ("text_position", []),
        ("extra", "lost"),
    ],
)
def test_invalid_v2_fields_are_preserved(tmp_path, field, value):
    data = {
        "version": 2,
        "device": "loupedeck-live-s",
        "buttons": [asdict(DEFAULT_BUTTONS[0]) for _ in range(15)],
    }
    data["buttons"][0][field] = value
    path = tmp_path / "config.json"
    path.write_text(json.dumps(data))
    original = path.read_bytes()
    with pytest.raises(ConfigError):
        load_config(path)
    assert path.read_bytes() == original


@pytest.mark.parametrize("mutation", ["missing", "count", "object", "extra", "version", "bool"])
def test_invalid_v2_structure(tmp_path, mutation):
    data = {
        "version": 2,
        "device": "loupedeck-live-s",
        "buttons": [asdict(DEFAULT_BUTTONS[0]) for _ in range(15)],
    }
    if mutation == "missing":
        del data["buttons"][0]["text"]
    elif mutation == "count":
        data["buttons"].pop()
    elif mutation == "object":
        data["buttons"][0] = "#FFFFFF"
    elif mutation == "extra":
        data["future"] = True
    else:
        data["version"] = True if mutation == "bool" else 4
    path = tmp_path / "config.json"
    path.write_text(json.dumps(data))
    original = path.read_bytes()
    with pytest.raises(ConfigError):
        load_config(path)
    assert path.read_bytes() == original


def test_v2_import_keeps_appearance_without_actions_and_never_writes(tmp_path):
    path = tmp_path / "config.json"
    buttons = tuple(
        replace(
            DEFAULT_BUTTONS[0],
            background=f"#{index:06X}",
            text=f"Taste {index}",
            icon="phosphor:house" if index % 2 else None,
            foreground="#ABCDEF" if index % 3 else None,
            text_position="above" if index % 2 else "below",
        )
        for index in range(15)
    )
    data = {
        "version": 2,
        "device": "loupedeck-live-s",
        "buttons": [asdict(button) for button in buttons],
    }
    path.write_text(json.dumps(data))
    original = path.read_bytes()
    assert load_config(path) == Configuration(buttons, DEFAULT_ACTIONS, vibration=True)
    assert path.read_bytes() == original


def test_v3_round_trip_preserves_every_action_type_and_vibration(tmp_path):
    path = tmp_path / "config.json"
    actions = (
        NoAction(),
        ProgramAction(command='editor "zwei Worte" && x'),
        ProgramAction(app="org.example.App"),
        ScriptAction("/home/ich/backup.sh", "--quick"),
        ScriptAction(),
        OutputAction("/home/ich/cpu.py", "--kurz", 60),
        ShortcutAction(("ControlLeft", "ShiftLeft", "KeyK")),
        ShortcutAction(("AltRight",), "hold"),
        *DEFAULT_ACTIONS[8:],
    )
    configuration = Configuration(DEFAULT_BUTTONS, actions, vibration=False)
    save_config(path, configuration)
    assert load_config(path) == configuration
    assert json.loads(path.read_text())["buttons"][3]["action"] == {
        "type": "script",
        "path": "/home/ich/backup.sh",
        "arguments": "--quick",
    }
    assert json.loads(path.read_text())["buttons"][6]["action"] == {
        "type": "shortcut",
        "keys": ["ControlLeft", "ShiftLeft", "KeyK"],
        "mode": "once",
    }


def _set_action(value):
    return lambda data: data["buttons"][7].update(action=value)


@pytest.mark.parametrize(
    "mutate",
    [
        _set_action({"type": "future", "speed": 3}),
        _set_action({"type": "none", "command": "true"}),
        _set_action({"type": "shortcut", "keys": ["KeyA", "KeyB"], "mode": "once"}),
        _set_action(None),
        lambda data: data["buttons"][7].pop("action"),
        lambda data: data["buttons"][7].update(extra=1),
        lambda data: data["buttons"].pop(),
        lambda data: data.update(buttons={}),
        lambda data: data.pop("vibration"),
        lambda data: data.update(vibration=1),
        lambda data: data.update(future=True),
    ],
)
def test_invalid_v3_is_preserved(tmp_path, mutate):
    data = v3_document()
    path = tmp_path / "config.json"
    path.write_text(json.dumps(data))
    assert load_config(path) == DEFAULT_CONFIGURATION
    mutate(data)
    path.write_text(json.dumps(data))
    original = path.read_bytes()
    with pytest.raises(ConfigError):
        load_config(path)
    assert path.read_bytes() == original
