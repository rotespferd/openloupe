import pytest
from PySide6.QtCore import QPointF
from PySide6.QtGui import QFont, QGuiApplication, QImage, QPainter, QTextLayout


@pytest.mark.parametrize("side", [90, 117, 135])
def test_retina_preview_draws_glyph_edges_at_screen_resolution(window, side, monkeypatch):
    window.text_editor.text.setPlainText("I")

    def unexpected_layout(*args):
        pytest.fail("Resizing or repainting must not lay out the text again")

    monkeypatch.setattr("openloupe.rendering._layout_text", unexpected_layout)
    button = window.buttons[0]
    button.setFixedSize(side, side)
    button.setChecked(False)
    button.clearFocus()
    actual = QImage(side * 2, side * 2, QImage.Format.Format_RGB32)
    actual.setDevicePixelRatio(2)
    actual.fill("#202020")
    button.render(actual)

    # Reference: the same device-space layout rasterized directly at Retina resolution.
    expected = QImage(side * 2, side * 2, QImage.Format.Format_RGB32)
    expected.setDevicePixelRatio(2)
    expected.fill("#202020")
    font = QFont(QGuiApplication.font())
    font.setWeight(QFont.Weight.DemiBold)
    font.setPixelSize(26)
    layout = QTextLayout("I", font)
    layout.beginLayout()
    line = layout.createLine()
    line.setLineWidth(78)
    line.setPosition(QPointF((78 - line.naturalTextWidth()) / 2, 0))
    layout.endLayout()
    painter = QPainter(expected)
    painter.scale(side / 90, side / 90)
    painter.setPen("#FFFFFF")
    layout.draw(painter, QPointF(6, 6 + (78 - line.height()) / 2))
    painter.end()
    assert actual == expected
