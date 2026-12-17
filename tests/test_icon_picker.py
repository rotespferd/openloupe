from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest

from openloupe.icon_picker import ENTRY_ROLE, IconPickerDialog
from openloupe.icons import IconCatalog, IconEntry


def test_filters_search_keywords_and_explicit_selection(app):
    catalog = IconCatalog()
    dialog = IconPickerDialog(catalog, "phosphor:house")
    selected = []
    dialog.icon_selected.connect(selected.append)
    assert dialog.proxy.rowCount() == len(catalog.entries)
    for index, library in ((1, "phosphor"), (2, "simple-icons"), (0, None)):
        dialog.library.setCurrentIndex(index)
        assert dialog.proxy.rowCount() == sum(
            library is None or entry.library == library for entry in catalog.entries
        )
    dialog.library.setCurrentIndex(1)
    dialog.search.setText("CONTACTS")
    ids = [dialog.proxy.index(i, 0).data(ENTRY_ROLE).id for i in range(dialog.proxy.rowCount())]
    assert "phosphor:address-book" in ids
    dialog.search.setText("ADDRESS_book")
    assert any(
        dialog.proxy.index(i, 0).data(ENTRY_ROLE).id == "phosphor:address-book"
        for i in range(dialog.proxy.rowCount())
    )
    dialog.search.setText("no-such-icon-xyzxyz")
    assert dialog.proxy.rowCount() == 0
    assert not dialog.empty.isHidden()
    assert not dialog.confirm.isEnabled()
    dialog.search.setText("")
    assert dialog.proxy.rowCount() == sum(e.library == "phosphor" for e in catalog.entries)
    assert selected == []
    dialog.view.setCurrentIndex(dialog.proxy.index(0, 0))
    expected = dialog.view.currentIndex().data(ENTRY_ROLE).id
    dialog.confirm.click()
    assert selected == [expected]
    assert dialog.result() == dialog.DialogCode.Accepted


def test_cancel_close_and_search_enter_do_not_select(app):
    for action in ("reject", "close", "enter"):
        dialog = IconPickerDialog(IconCatalog(), "phosphor:house")
        selected = []
        dialog.icon_selected.connect(selected.append)
        dialog.show()
        app.processEvents()
        if action == "enter":
            dialog.search.setFocus()
            QTest.keyClick(dialog.search, Qt.Key.Key_Return)
            app.processEvents()
        else:
            getattr(dialog, action)()
        assert selected == []
        dialog.reject()


def test_keyboard_activation_confirms_once(app):
    dialog = IconPickerDialog(IconCatalog(), "phosphor:house")
    selected = []
    dialog.icon_selected.connect(selected.append)
    dialog.show()
    dialog.view.setFocus()
    app.processEvents()
    QTest.keyClick(dialog.view, Qt.Key.Key_Return)
    assert selected == ["phosphor:house"]
    assert dialog.result() == dialog.DialogCode.Accepted


def test_large_catalog_is_lazy_and_thumbnail_cache_bounded(app):
    catalog = IconCatalog(
        [
            IconEntry(f"phosphor:test-{i}", "phosphor", f"Test {i:05d}", (), "phosphor/house.svg")
            for i in range(10_000)
        ],
        {},
    )
    dialog = IconPickerDialog(catalog, None)
    assert not dialog.delegate.cache
    dialog.show()
    app.processEvents()
    assert 0 < len(dialog.delegate.cache) < 100
    dialog.view.scrollToBottom()
    app.processEvents()
    dialog.search.setText("Test 09999")
    app.processEvents()
    assert dialog.proxy.rowCount() == 1
    entry = dialog.proxy.index(0, 0).data(ENTRY_ROLE)
    assert entry.id == "phosphor:test-9999"
    assert dialog.delegate.thumbnail(entry, 48, QColor("black")) == (
        dialog.delegate.thumbnail(catalog.entries[0], 48, QColor("black"))
    )
    for item in catalog.entries[:300]:
        dialog.delegate.thumbnail(item, 48, QColor("black"))
    assert len(dialog.delegate.cache) == 256
    dialog.reject()
