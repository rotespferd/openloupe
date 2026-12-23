from dataclasses import replace

import pytest
from PySide6.QtGui import QColor, QFont, QGuiApplication, QImage, QPainter

from openloupe.config import ButtonAppearance
from openloupe.protocol import rgb565
from openloupe.rendering import _layout_text, _rgb565, foreground_color, render_button


def ink_bounds(image, background="#000000"):
    pixels = [
        (x, y)
        for y in range(90)
        for x in range(90)
        if image.pixelColor(x, y).name().upper() != background
    ]
    assert pixels
    xs, ys = zip(*pixels, strict=True)
    return min(xs), min(ys), max(xs), max(ys)


def test_empty_and_whitespace_are_background_only(app):
    for text in ("", " \n\t "):
        rendered = render_button(ButtonAppearance(background="#123456", text=text))
        assert rendered.image.size().toTuple() == (90, 90)
        assert rendered.image.devicePixelRatio() == 1
        assert rendered.rgb565 == rgb565("#123456") * 8100
        assert not rendered.text_overflow


@pytest.mark.parametrize("text", ["Grüße", "Ä\nÖ", "Ä\n\nÖ", "Donaudampfschifffahrt", "<b>Ä</b>"])
def test_plain_unicode_wrapping_and_padding(app, text):
    rendered = render_button(ButtonAppearance(background="#000000", text=text))
    assert not rendered.text_overflow
    left, top, right, bottom = ink_bounds(rendered.image)
    assert 6 <= left <= right < 84
    assert 6 <= top <= bottom < 84
    assert abs((left + right) / 2 - 44.5) <= 3
    assert abs((top + bottom) / 2 - 44.5) <= 5
    assert len(rendered.rgb565) == 16200
    # Every output pixel must describe the very same preview image, in little endian.
    for y in range(90):
        for x in range(90):
            offset = (y * 90 + x) * 2
            assert rendered.rgb565[offset : offset + 2] == rgb565(
                rendered.image.pixelColor(x, y).name()
            )


def test_manual_line_breaks_and_empty_lines_are_preserved(app):
    font = QFont(QGuiApplication.font())
    font.setPixelSize(10)
    layouts, height, overflow = _layout_text("Ä\n\nÖ\n", font)
    assert not overflow
    assert [layout.text() for layout in layouts] == ["Ä", "", "Ö", ""]
    assert height > 3 * layouts[0].lineAt(0).height()
    assert layouts[2].lineAt(0).position().y() > 1.5 * layouts[0].lineAt(0).height()


def test_font_shrinks_and_long_word_wraps_at_minimum(app):
    font = QFont(QGuiApplication.font())
    font.setWeight(QFont.Weight.DemiBold)
    text = "M" * 35
    font.setPixelSize(26)
    assert _layout_text(text, font)[2]
    font.setPixelSize(10)
    layouts, _, overflow = _layout_text(text, font)
    assert not overflow
    assert sum(layout.lineCount() for layout in layouts) > 1
    assert not render_button(ButtonAppearance(text=text)).text_overflow


def test_extreme_text_stops_layout_early_and_reports_overflow(app):
    text = "W" * 100_000
    font = QFont(QGuiApplication.font())
    font.setPixelSize(10)
    layouts, height, overflow = _layout_text(text, font)
    assert overflow
    assert height < 110
    assert sum(layout.lineCount() for layout in layouts) < 10
    appearance = ButtonAppearance(background="#000000", text=text)
    rendered = render_button(appearance)
    assert rendered.text_overflow
    assert appearance.text == text
    left, top, right, bottom = ink_bounds(rendered.image)
    assert 6 <= left <= right < 84
    assert 6 <= top <= bottom < 84


def test_automatic_and_manual_foreground(app):
    black = ButtonAppearance(background="#000000", text="M")
    white = replace(black, background="#FFFFFF")
    assert foreground_color(black).name() == "#ffffff"
    assert foreground_color(white).name() == "#000000"
    manual = replace(white, foreground="#FF0000")
    assert foreground_color(manual).name() == "#ff0000"
    assert foreground_color(replace(manual, background="#000000")).name() == "#ff0000"
    assert foreground_color(replace(manual, foreground=None)).name() == "#000000"
    assert render_button(manual).image != render_button(white).image


def test_unresolved_icon_does_not_change_text_layout(app):
    appearance = ButtonAppearance(text="Grüße")
    assert (
        render_button(appearance).image
        == render_button(replace(appearance, icon="phosphor:house")).image
    )


def test_each_line_and_complete_block_are_centered(app):
    font = QFont(QGuiApplication.font())
    font.setPixelSize(16)
    layouts, height, overflow = _layout_text("Breiter\nI\nÄÖ", font)
    assert not overflow
    assert 0 < height <= 78
    for layout in layouts:
        for index in range(layout.lineCount()):
            line = layout.lineAt(index)
            # Qt stores line positions in steps of 1/64 pixel.
            center = line.position().x() + line.naturalTextWidth() / 2
            assert center == pytest.approx(39, abs=1 / 64)
    rendered = render_button(ButtonAppearance(background="#000000", text="Breiter\nI\nÄÖ"))
    left, top, right, bottom = ink_bounds(rendered.image)
    assert abs((left + right) / 2 - 44.5) <= 3
    assert abs((top + bottom) / 2 - 44.5) <= 5


def test_renderer_chooses_largest_fitting_size_including_minimum(app, monkeypatch):
    from openloupe import rendering

    font = QFont(QGuiApplication.font())
    font.setWeight(QFont.Weight.DemiBold)
    # Derive a boundary from this platform's font metrics, rather than a glyph snapshot.
    for count in range(10, 300):
        text = "M" * count
        font.setPixelSize(11)
        too_large = _layout_text(text, font)[2]
        font.setPixelSize(10)
        fits = not _layout_text(text, font)[2]
        if too_large and fits:
            break
    else:
        pytest.fail("No text fitting only at the minimum font size found")
    sizes = []
    original = rendering._layout_text

    def layout(text, font):
        sizes.append(font.pixelSize())
        return original(text, font)

    monkeypatch.setattr(rendering, "_layout_text", layout)
    assert not render_button(ButtonAppearance(text=text)).text_overflow
    assert sizes == list(range(26, 9, -1))
    sizes.clear()
    assert not render_button(ButtonAppearance(text="I")).text_overflow
    assert sizes == [26]


@pytest.mark.parametrize(
    "text", ["dictate", "abcdefgh", "dictate Grüße", "😀 dictate", "dictate\nGrüße"]
)
def test_short_words_shrink_before_breaking_inside_word(app, monkeypatch, text):
    from openloupe import rendering

    measured = []
    original = rendering._layout_text

    def layout(text, font):
        result = original(text, font)
        measured.append((font.pixelSize(), result))
        return result

    monkeypatch.setattr(rendering, "_layout_text", layout)
    rendered = render_button(ButtonAppearance(text=text))
    assert not rendered.text_overflow
    size, (layouts, _, overflow) = measured[-1]
    assert not overflow
    lines = []
    for paragraph in layouts:
        encoded = paragraph.text().encode("utf-16-le")
        for index in range(paragraph.lineCount()):
            line = paragraph.lineAt(index)
            start, end = line.textStart(), line.textStart() + line.textLength()
            lines.append(encoded[start * 2 : end * 2].decode("utf-16-le").strip())
    assert all(any(word in line for line in lines) for word in text.split())
    if text in ("dictate", "abcdefgh"):
        assert len(lines) == 1
        if measured[0][1][2]:
            assert size < 26
    if "\n" in text:
        assert len(layouts) == 2


def test_words_from_nine_characters_can_still_wrap(app):
    font = QFont(QGuiApplication.font())
    font.setWeight(QFont.Weight.DemiBold)
    font.setPixelSize(26)
    layouts, _, overflow = _layout_text("abcdefghi", font)
    assert not overflow
    assert layouts[0].lineCount() > 1


@pytest.mark.parametrize("background", ["#000000", "#FFFFFF", "#C00000"])
def test_highlight_is_visible_everywhere_and_identical_in_preview(app, background):
    appearance = ButtonAppearance(background=background, text="Hi")
    normal, highlighted = render_button(appearance), render_button(appearance, highlighted=True)
    corner = highlighted.image.pixelColor(0, 0)
    before = normal.image.pixelColor(0, 0)
    assert max(abs(corner.red() - before.red()), abs(corner.green() - before.green())) >= 60
    assert ink_bounds(highlighted.image, corner.name().upper()) == ink_bounds(
        normal.image, background
    )
    preview = QImage(90, 90, QImage.Format.Format_RGB32)
    painter = QPainter(preview)
    highlighted.paint_preview(painter)
    painter.end()
    assert preview == highlighted.image
    assert render_button(appearance).rgb565 == normal.rgb565


def test_rgb565_truncates_every_channel_without_dithering(app):
    image = QImage(3, 256, QImage.Format.Format_RGB32)  # Odd width: Qt pads its rows.
    for level in range(256):
        for x, color in enumerate(
            (QColor(level, 0, 255 - level), QColor(0, level, 0), QColor(level, level, level))
        ):
            image.setPixelColor(x, level, color)
    expected = [
        rgb565(image.pixelColor(x, y).name())
        for y in range(image.height())
        for x in range(image.width())
    ]
    assert _rgb565(image) == b"".join(expected)
