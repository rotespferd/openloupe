"""Virtualized offline icon browser with explicit, cancellable selection."""

from collections import OrderedDict

from PySide6.QtCore import QAbstractListModel, QRect, QSize, QSortFilterProxyModel, Qt, Signal
from PySide6.QtGui import QPalette
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QLineEdit,
    QListView,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QVBoxLayout,
)

from .icons import IconCatalog, normalize_search
from .svg import icon_image

ENTRY_ROLE = int(Qt.ItemDataRole.UserRole) + 1
SEARCH_ROLE = ENTRY_ROLE + 1
LIBRARIES = {"phosphor": "Phosphor", "simple-icons": "Simple Icons"}


class IconListModel(QAbstractListModel):
    def __init__(self, catalog, parent=None):
        super().__init__(parent)
        self.entries = catalog.entries
        self._search = tuple(entry.search_text for entry in self.entries)

    def rowCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.entries)

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or not 0 <= index.row() < len(self.entries):
            return None
        entry = self.entries[index.row()]
        if role == Qt.ItemDataRole.DisplayRole:
            return entry.name
        if role == Qt.ItemDataRole.ToolTipRole:
            return f"{entry.name} · {LIBRARIES[entry.library]}"
        if role == ENTRY_ROLE:
            return entry
        if role == SEARCH_ROLE:
            return self._search[index.row()]
        return None


class IconFilterModel(QSortFilterProxyModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.words = ()
        self.library = None

    def set_search(self, text):
        self.words = tuple(normalize_search(text).split())
        self.invalidate()

    def set_library(self, library):
        self.library = library
        self.invalidate()

    def filterAcceptsRow(self, row, parent):
        index = self.sourceModel().index(row, 0, parent)
        entry = index.data(ENTRY_ROLE)
        return (self.library is None or entry.library == self.library) and all(
            word in index.data(SEARCH_ROLE) for word in self.words
        )


class IconDelegate(QStyledItemDelegate):
    CACHE_LIMIT = 256

    def __init__(self, catalog, parent=None):
        super().__init__(parent)
        self.catalog = catalog
        self.cache = OrderedDict()

    def sizeHint(self, option, index):
        return QSize(140, 108)

    def thumbnail(self, entry, side, color):
        key = (entry.id, side, color.rgba())
        if key not in self.cache:
            self.cache[key] = icon_image(self.catalog.svg(entry.id) or b"", side, color)
            if len(self.cache) > self.CACHE_LIMIT:
                self.cache.popitem(last=False)
        self.cache.move_to_end(key)
        return self.cache[key]

    def paint(self, painter, option, index):
        entry = index.data(ENTRY_ROLE)
        if entry is None:
            return
        styled = QStyleOptionViewItem(option)
        self.initStyleOption(styled, index)
        styled.text = ""
        style = styled.widget.style()
        style.drawControl(style.ControlElement.CE_ItemViewItem, styled, painter, styled.widget)
        selected = bool(option.state & style.StateFlag.State_Selected)
        role = QPalette.ColorRole.HighlightedText if selected else QPalette.ColorRole.Text
        color = option.palette.color(role)
        painter.save()
        painter.setClipRect(option.rect)
        ratio = painter.device().devicePixelRatioF()
        image = self.thumbnail(entry, max(1, round(48 * ratio)), color)
        rect = option.rect
        painter.drawImage(QRect(rect.center().x() - 24, rect.top() + 6, 48, 48), image)
        painter.setPen(color)
        metrics = option.fontMetrics
        name = metrics.elidedText(entry.name, Qt.TextElideMode.ElideRight, rect.width() - 12)
        painter.drawText(rect.adjusted(6, 58, -6, -26), Qt.AlignmentFlag.AlignCenter, name)
        painter.drawText(
            rect.adjusted(6, 82, -6, -4), Qt.AlignmentFlag.AlignCenter, LIBRARIES[entry.library]
        )
        painter.restore()


class IconPickerDialog(QDialog):
    icon_selected = Signal(str)

    def __init__(self, catalog: IconCatalog, current_icon_id: str | None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Icon auswählen")
        self.setModal(True)
        self.resize(760, 580)
        layout = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Icons suchen (englische Namen und Suchbegriffe)")
        self.search.setAccessibleName("Icons suchen")
        layout.addWidget(self.search)
        self.library = QComboBox()
        for label, library in (("Alle", None), ("Symbole", "phosphor"), ("Marken", "simple-icons")):
            self.library.addItem(label, library)
        self.library.setAccessibleName("Icon-Katalog")
        layout.addWidget(self.library)
        self.model = IconListModel(catalog, self)
        self.proxy = IconFilterModel(self)
        self.proxy.setSourceModel(self.model)
        self.view = QListView()
        self.view.setViewMode(QListView.ViewMode.IconMode)
        self.view.setResizeMode(QListView.ResizeMode.Adjust)
        self.view.setMovement(QListView.Movement.Static)
        self.view.setUniformItemSizes(True)
        self.view.setGridSize(QSize(140, 108))
        self.view.setLayoutMode(QListView.LayoutMode.Batched)
        self.view.setModel(self.proxy)
        self.delegate = IconDelegate(catalog, self.view)
        self.view.setItemDelegate(self.delegate)
        layout.addWidget(self.view, 1)
        self.empty = QLabel("Keine passenden Icons gefunden.")
        layout.addWidget(self.empty)
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.confirm = self.buttons.button(QDialogButtonBox.StandardButton.Ok)
        self.confirm.setText("Auswählen")
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Abbrechen")
        # Enter in the search field must not accidentally confirm a highlighted result.
        self.confirm.setAutoDefault(False)
        self.confirm.setDefault(False)
        self.buttons.accepted.connect(self.accept_selection)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.search.textChanged.connect(self.search_changed)
        self.library.currentIndexChanged.connect(self.library_changed)
        self.view.activated.connect(lambda index: self.accept_selection())
        self.view.selectionModel().currentChanged.connect(lambda *_: self.update_state())
        current = catalog.resolve(current_icon_id)
        if current is not None:
            row = self.model.entries.index(current)
            self.view.setCurrentIndex(self.proxy.mapFromSource(self.model.index(row)))
        self.update_state()

    def search_changed(self, text):
        self.proxy.set_search(text)
        self.update_state()

    def library_changed(self):
        self.proxy.set_library(self.library.currentData())
        self.update_state()

    def update_state(self):
        self.empty.setVisible(self.proxy.rowCount() == 0)
        self.confirm.setEnabled(self.view.currentIndex().isValid())

    def accept_selection(self):
        entry = self.view.currentIndex().data(ENTRY_ROLE)
        if entry is not None:
            self.icon_selected.emit(entry.id)
            self.accept()

    def keyPressEvent(self, event):
        if (
            event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
            and self.focusWidget() is self.search
        ):
            event.accept()
            return
        super().keyPressEvent(event)
