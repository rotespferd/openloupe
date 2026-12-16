import json
from dataclasses import replace

import pytest

from openloupe.config import DEFAULT_BUTTONS, DEFAULT_COLORS, ConfigError, load_config, save_config


def test_missing_file_and_round_trip(tmp_path):
    path = tmp_path / "nested" / "config.json"
    assert load_config(path) == DEFAULT_BUTTONS
    colors = (replace(DEFAULT_BUTTONS[0], background="#abcdef"),) + DEFAULT_BUTTONS[1:]
    save_config(path, colors)
    assert (
        load_config(path)
        == (replace(DEFAULT_BUTTONS[0], background="#ABCDEF"),) + DEFAULT_BUTTONS[1:]
    )
    assert json.loads(path.read_text())["version"] == 2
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
    save_config(path, DEFAULT_BUTTONS)
    original = path.read_bytes()

    def fail(*args):
        raise OSError("disk error")

    monkeypatch.setattr("openloupe.config.os.replace", fail)
    with pytest.raises(OSError):
        save_config(path, (replace(DEFAULT_BUTTONS[0], background="#FFFFFF"),) * 15)
    assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [path]


def test_v2_round_trip_preserves_all_fields(tmp_path):
    path = tmp_path / "config.json"
    button = replace(
        DEFAULT_BUTTONS[0],
        background="#abcdef",
        text="  Grüße\n世界  ",
        icon="simple-icons:missing-brand",
        foreground="#123abc",
        text_position="above",
    )
    save_config(path, (button,) * 15)
    assert load_config(path) == (replace(button, background="#ABCDEF", foreground="#123ABC"),) * 15


def test_v1_import_keeps_positions_and_never_writes(tmp_path):
    path = tmp_path / "config.json"
    colors = [f"#{index:06X}" for index in range(15)]
    path.write_text(json.dumps({"version": 1, "device": "loupedeck-live-s", "colors": colors}))
    original = path.read_bytes()
    buttons = load_config(path)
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
    from dataclasses import asdict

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
    from dataclasses import asdict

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
        data["version"] = True if mutation == "bool" else 3
    path = tmp_path / "config.json"
    path.write_text(json.dumps(data))
    original = path.read_bytes()
    with pytest.raises(ConfigError):
        load_config(path)
    assert path.read_bytes() == original
