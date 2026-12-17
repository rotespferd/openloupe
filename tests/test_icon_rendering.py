from dataclasses import replace

import pytest
from PySide6.QtGui import QImage, QPainter

from openloupe.config import ButtonAppearance
from openloupe.rendering import render_button


def rectangle(width=100, height=100):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}">'
        f'<path fill="red" d="M0 0H{width}V{height}H0Z"/></svg>'
    ).encode()


def bounds(image):
    points = [
        (x, y) for y in range(90) for x in range(90) if image.pixelColor(x, y).name() != "#000000"
    ]
    xs, ys = zip(*points, strict=True)
    return min(xs), min(ys), max(xs), max(ys)


@pytest.mark.parametrize(
    "width,height,expected",
    [
        (100, 100, (6, 6, 83, 83)),
        (200, 50, (6, 35, 83, 54)),
        (50, 200, (35, 6, 54, 83)),
    ],
)
def test_icon_alone_uses_complete_proportional_inner_area(app, width, height, expected):
    result = render_button(
        ButtonAppearance(background="#000000", icon="phosphor:test"), rectangle(width, height)
    )
    assert not result.icon_missing
    assert bounds(result.image) == expected


@pytest.mark.parametrize("position", ["above", "below"])
def test_combination_is_centered_separated_and_smaller(app, position):
    appearance = ButtonAppearance(
        background="#000000", text="I", icon="phosphor:test", text_position=position
    )
    result = render_button(appearance, rectangle())
    assert not result.text_overflow
    rows = [
        sum(result.image.pixelColor(x, y).name() == "#ffffff" for x in range(90)) for y in range(90)
    ]
    icon_rows = [y for y, count in enumerate(rows) if count == 40]
    text_rows = [y for y, count in enumerate(rows) if 0 < count < 40]
    assert len(icon_rows) == 40
    assert text_rows
    if position == "above":
        assert max(text_rows) + 4 < min(icon_rows)
    else:
        assert max(icon_rows) + 4 < min(text_rows)
    assert abs((min(icon_rows + text_rows) + max(icon_rows + text_rows)) / 2 - 44.5) <= 4
    # The same painting method feeds the device raster and enlarged preview.
    preview = QImage(90, 90, QImage.Format.Format_RGB32)
    painter = QPainter(preview)
    result.paint_preview(painter)
    painter.end()
    assert preview == result.image


def test_combined_overflow_does_not_paint_over_icon(app):
    appearance = ButtonAppearance(
        background="#000000", text="Long text " * 100, icon="phosphor:test", text_position="above"
    )
    result = render_button(appearance, rectangle())
    assert result.text_overflow
    assert all(
        result.image.pixelColor(x, y).name() == "#ffffff"
        for y in range(44, 84)
        for x in range(25, 65)
    )


def test_missing_invalid_and_empty_text_fall_back_without_content_loss(app):
    appearance = ButtonAppearance(text="Hello", icon="phosphor:test")
    for svg in (None, b"invalid", b'<svg xmlns="http://www.w3.org/2000/svg"/>'):
        result = render_button(appearance, svg)
        assert result.icon_missing
        assert result.image == render_button(replace(appearance, icon=None)).image
    assert (
        render_button(replace(appearance, text=" \n"), rectangle()).image
        == render_button(replace(appearance, text=""), rectangle()).image
    )


def test_icon_and_text_share_manual_and_automatic_color(app):
    appearance = ButtonAppearance(background="#000000", text="I", icon="phosphor:test")
    for background, foreground, expected in (
        ("#000000", None, "#ffffff"),
        ("#ffffff", None, "#000000"),
        ("#000000", "#00ff00", "#00ff00"),
        ("#ffffff", "#00ff00", "#00ff00"),
    ):
        result = render_button(
            replace(appearance, background=background, foreground=foreground), rectangle()
        )
        assert result.image.pixelColor(45, 20).name() == expected
        assert any(
            result.image.pixelColor(x, y).name() == expected
            for y in range(65, 80)
            for x in range(20, 70)
        )
