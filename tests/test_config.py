import json

import pytest

from openloupe.config import DEFAULT_COLORS, ConfigError, load_config, save_config


def test_missing_file_and_round_trip(tmp_path):
    path = tmp_path / "nested" / "config.json"
    assert load_config(path) == DEFAULT_COLORS
    colors = ("#abcdef",) + DEFAULT_COLORS[1:]
    save_config(path, colors)
    assert load_config(path) == ("#ABCDEF",) + DEFAULT_COLORS[1:]
    assert json.loads(path.read_text())["version"] == 1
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
    save_config(path, DEFAULT_COLORS)
    original = path.read_bytes()

    def fail(*args):
        raise OSError("disk error")

    monkeypatch.setattr("openloupe.config.os.replace", fail)
    with pytest.raises(OSError):
        save_config(path, ("#FFFFFF",) * 15)
    assert path.read_bytes() == original
    assert list(tmp_path.iterdir()) == [path]
