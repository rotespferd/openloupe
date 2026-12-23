import json

import pytest

from openloupe.script_output import MAX_TEXT_LENGTH, ScriptOutput, parse_output


@pytest.mark.parametrize(
    "data,text",
    [
        (b"", ""),
        (b"\n\n", ""),
        (b"CPU\n42 %\n", "CPU\n42 %"),
        (b"CPU\r\n42\r\n", "CPU\n42"),
        (b"\n  eingerueckt ", "\n  eingerueckt "),
        ("Grüße 👋".encode(), "Grüße 👋"),
        (b"gr\xfcn", "gr�n"),
        (b'{"text": "93 %"', '{"text": "93 %"'),
        (b"42", "42"),
        (b"true", "true"),
        (b'"zitiert"', '"zitiert"'),
        (b'["a", 1]', '["a", 1]'),
        (b"[" * 1500, "[" * 1500),
    ],
)
def test_anything_but_a_json_object_is_literal_text(data, text):
    assert parse_output(data) == ScriptOutput(text)


def test_deeply_nested_output_is_text_instead_of_a_crash():
    output = parse_output(b"[" * 500_000)
    assert output.text == "[" * MAX_TEXT_LENGTH


@pytest.mark.parametrize(
    "fields,expected",
    [
        ({}, ScriptOutput()),
        ({"text": "93 %", "background": "#c00000"}, ScriptOutput("93 %", "#C00000")),
        ({"foreground": "#00ff00"}, ScriptOutput(foreground="#00FF00")),
        ({"text": "Zeile 1\nZeile 2", "icon": 3}, ScriptOutput("Zeile 1\nZeile 2")),
    ],
)
def test_json_object_sets_text_and_colors(fields, expected):
    assert parse_output(json.dumps(fields).encode() + b"\n") == expected


@pytest.mark.parametrize(
    "name,value",
    [
        ("text", 42),
        ("text", None),
        ("background", "red"),
        ("background", "#FFF"),
        ("foreground", 0),
        ("foreground", None),
    ],
)
def test_invalid_field_counts_as_missing_and_is_named(name, value):
    valid = {"text": "ok", "background": "#112233", "foreground": "#445566"}
    output = parse_output(json.dumps(valid | {name: value}).encode())
    remaining = {key: valid[key] for key in valid if key != name}
    assert output == ScriptOutput(**remaining, warnings=output.warnings)
    assert len(output.warnings) == 1
    assert f"„{name}“" in output.warnings[0]


def test_unpaired_surrogate_is_replaced_and_pairs_are_kept():
    data = json.dumps({"text": "a\ud800b 😀"}).encode()  # Escapes everything as \uXXXX.
    assert parse_output(data).text == "a\ufffdb 😀"


def test_text_beyond_any_button_is_shortened_with_a_warning():
    output = parse_output(b"x" * (MAX_TEXT_LENGTH + 1))
    assert output.text == "x" * MAX_TEXT_LENGTH
    assert "gekürzt" in output.warnings[0]
    assert parse_output(b"x" * MAX_TEXT_LENGTH).warnings == ()
