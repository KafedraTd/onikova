from __future__ import annotations

from typing import Optional

from PySide6.QtCore import QModelIndex, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetrics, QStandardItem, QStandardItemModel
from PySide6.QtWidgets import QTreeView, QVBoxLayout, QWidget

from client.widgets.material_icons import icon as material_icon

ROLE_KIND = Qt.ItemDataRole.UserRole + 1
ROLE_EMPTY = Qt.ItemDataRole.UserRole + 2
ROLE_COUNT = Qt.ItemDataRole.UserRole + 3
ROLE_LABEL = Qt.ItemDataRole.UserRole + 4

COLOR_MUTED = "#64748b"
COLOR_EMPTY = "#94a3b8"
COLOR_ACTIVE = "#2563eb"  # как у открытой папки-месяца


class DateTreeWidget(QWidget):
    """Year -> month -> day filter tree with Material-style icons."""

    filter_changed = Signal(object, object, object)  # year, month, day
    width_changed = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.tree = QTreeView()
        self.tree.setHeaderHidden(True)
        self.tree.setIconSize(QSize(18, 18))
        self.tree.setAnimated(True)
        self.tree.setExpandsOnDoubleClick(True)
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tree.setStyleSheet(
            f"""
            QTreeView::item:selected {{
                background-color: #dbeafe;
                color: {COLOR_ACTIVE};
            }}
            QTreeView::item:selected:active {{
                background-color: #dbeafe;
                color: {COLOR_ACTIVE};
            }}
            """
        )
        self.model = QStandardItemModel()
        self.tree.setModel(self.model)
        self.tree.clicked.connect(self._on_click)
        self.tree.expanded.connect(self._on_expanded)
        self.tree.collapsed.connect(self._on_collapsed)
        self.tree.selectionModel().selectionChanged.connect(self._on_selection_changed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.tree)
        self._nodes: dict[str, tuple] = {}
        self._items_by_key: dict[str, QStandardItem] = {}
        self._selected_day_item: Optional[QStandardItem] = None

    def preferred_content_width(self) -> int:
        """Ширина, достаточная для полностью раскрытого дерева (дата + счётчик)."""
        fm = QFontMetrics(self.tree.font())
        indent = self.tree.indentation()
        icon = self.tree.iconSize().width() + 8
        # индикатор ветки + отступы
        pad = 36
        max_w = 140
        root = self.model.invisibleRootItem()

        def walk(parent: QStandardItem, depth: int) -> None:
            nonlocal max_w
            for i in range(parent.rowCount()):
                item = parent.child(i)
                if item is None:
                    continue
                text_w = fm.horizontalAdvance(item.text())
                # bold selected day may be slightly wider
                max_w = max(max_w, depth * indent + icon + text_w + pad)
                walk(item, depth + 1)

        walk(root, 0)
        sb = self.tree.verticalScrollBar().sizeHint().width()
        return max_w + sb

    def fit_panel_width(self) -> int:
        w = self.preferred_content_width()
        self.setFixedWidth(w)
        self.width_changed.emit(w)
        return w

    def clear_filter(self) -> None:
        self.tree.clearSelection()
        self._restyle_day(self._selected_day_item, selected=False)
        self._selected_day_item = None
        self.filter_changed.emit(None, None, None)

    def _collect_expanded_keys(self) -> set[str]:
        keys: set[str] = set()
        root = self.model.invisibleRootItem()

        def walk(parent: QStandardItem) -> None:
            for i in range(parent.rowCount()):
                item = parent.child(i)
                if item is None:
                    continue
                idx = self.model.indexFromItem(item)
                if self.tree.isExpanded(idx):
                    key = item.data(Qt.ItemDataRole.UserRole)
                    if key:
                        keys.add(key)
                walk(item)

        walk(root)
        return keys

    def _selected_key(self) -> Optional[str]:
        indexes = self.tree.selectionModel().selectedIndexes()
        if not indexes:
            return None
        return indexes[0].data(Qt.ItemDataRole.UserRole)

    def load_tree(self, nodes: list[dict]) -> None:
        expanded = self._collect_expanded_keys()
        selected = self._selected_key()
        had_content = self.model.rowCount() > 0

        self.model.clear()
        self._nodes.clear()
        self._items_by_key.clear()
        self._selected_day_item = None
        root = self.model.invisibleRootItem()
        for year_node in nodes:
            y_item = self._make_item(year_node, kind="year")
            root.appendRow(y_item)
            for month_node in year_node.get("children", []):
                m_item = self._make_item(month_node, kind="month")
                y_item.appendRow(m_item)
                for day_node in month_node.get("children", []):
                    d_item = self._make_item(day_node, kind="day")
                    m_item.appendRow(d_item)

        if had_content and expanded:
            self._restore_expanded(expanded)
        else:
            self.tree.expandToDepth(0)
        self._refresh_month_icons()
        if selected and selected in self._items_by_key:
            self._select_item(self._items_by_key[selected])
        self.fit_panel_width()

    def _restore_expanded(self, keys: set[str]) -> None:
        for key in keys:
            item = self._items_by_key.get(key)
            if item is None:
                continue
            idx = self.model.indexFromItem(item)
            self.tree.setExpanded(idx, True)
            parent = item.parent()
            while parent is not None:
                pidx = self.model.indexFromItem(parent)
                self.tree.setExpanded(pidx, True)
                parent = parent.parent()

    def _select_item(self, item: QStandardItem) -> None:
        idx = self.model.indexFromItem(item)
        self.tree.setCurrentIndex(idx)
        self.tree.scrollTo(idx)

    def _make_item(self, node: dict, *, kind: str) -> QStandardItem:
        label = str(node.get("label", ""))
        count = int(node.get("count", 0) or 0)
        empty = bool(node.get("empty"))
        text = f"{label} ({count})"
        item = QStandardItem(text)
        item.setEditable(False)
        key = node.get("key", "")
        item.setData(key, Qt.ItemDataRole.UserRole)
        item.setData(kind, ROLE_KIND)
        item.setData(empty, ROLE_EMPTY)
        item.setData(count, ROLE_COUNT)
        item.setData(label, ROLE_LABEL)
        year = node.get("year")
        month = node.get("month")
        day = node.get("day")
        self._nodes[key] = (
            int(year) if year is not None else None,
            int(month) if month is not None else None,
            int(day) if day is not None else None,
        )
        self._items_by_key[key] = item
        self._apply_icon(item, open_folder=False, selected=False)
        if empty and kind == "month":
            item.setForeground(QBrush(QColor(COLOR_EMPTY)))
            font = item.font()
            font.setItalic(True)
            item.setFont(font)
        return item

    def _apply_icon(
        self,
        item: QStandardItem,
        *,
        open_folder: bool,
        selected: bool,
    ) -> None:
        kind = item.data(ROLE_KIND)
        empty = bool(item.data(ROLE_EMPTY))
        count = int(item.data(ROLE_COUNT) or 0)
        if kind == "year":
            item.setIcon(material_icon("today", COLOR_MUTED if not selected else COLOR_ACTIVE))
        elif kind == "month":
            if empty or count == 0:
                name = "folder"
                color = COLOR_EMPTY
            elif open_folder:
                name = "folder_open"
                color = COLOR_ACTIVE
            else:
                name = "folder_check"
                color = COLOR_MUTED
            item.setIcon(material_icon(name, color))
        elif kind == "day":
            # тот же синий, что у открытой папки-месяца
            color = COLOR_ACTIVE if selected else COLOR_MUTED
            item.setIcon(material_icon("description", color))

    def _refresh_month_icons(self) -> None:
        root = self.model.invisibleRootItem()
        for yi in range(root.rowCount()):
            year = root.child(yi)
            for mi in range(year.rowCount()):
                month = year.child(mi)
                idx = self.model.indexFromItem(month)
                open_folder = self.tree.isExpanded(idx) and int(month.data(ROLE_COUNT) or 0) > 0
                self._apply_icon(month, open_folder=open_folder, selected=False)

    def _on_expanded(self, index: QModelIndex) -> None:
        item = self.model.itemFromIndex(index)
        if item and item.data(ROLE_KIND) == "month":
            self._apply_icon(
                item,
                open_folder=int(item.data(ROLE_COUNT) or 0) > 0,
                selected=False,
            )

    def _on_collapsed(self, index: QModelIndex) -> None:
        item = self.model.itemFromIndex(index)
        if item and item.data(ROLE_KIND) == "month":
            self._apply_icon(item, open_folder=False, selected=False)

    def _restyle_day(self, item: Optional[QStandardItem], *, selected: bool) -> None:
        if not item:
            return
        self._apply_icon(item, open_folder=False, selected=selected)
        if selected:
            item.setForeground(QBrush(QColor(COLOR_ACTIVE)))
            font = QFont(item.font())
            font.setBold(True)
            item.setFont(font)
        else:
            item.setForeground(QBrush(QColor("#0f172a")))
            font = QFont(item.font())
            font.setBold(False)
            item.setFont(font)

    def _on_selection_changed(self, *_args) -> None:
        indexes = self.tree.selectionModel().selectedIndexes()
        new_day = None
        if indexes:
            item = self.model.itemFromIndex(indexes[0])
            if item and item.data(ROLE_KIND) == "day":
                new_day = item
        if self._selected_day_item is new_day:
            if new_day is not None:
                self._restyle_day(new_day, selected=True)
            return
        self._restyle_day(self._selected_day_item, selected=False)
        self._selected_day_item = new_day
        self._restyle_day(self._selected_day_item, selected=True)

    def _on_click(self, index: QModelIndex) -> None:
        item = self.model.itemFromIndex(index)
        if item is not None:
            parent = item.parent()
            while parent is not None:
                pidx = self.model.indexFromItem(parent)
                if not self.tree.isExpanded(pidx):
                    self.tree.setExpanded(pidx, True)
                parent = parent.parent()
            if item.data(ROLE_KIND) == "day":
                self._restyle_day(item, selected=True)
                self._selected_day_item = item
        key = index.data(Qt.ItemDataRole.UserRole)
        year, month, day = self._nodes.get(key, (None, None, None))
        self.filter_changed.emit(year, month, day)
