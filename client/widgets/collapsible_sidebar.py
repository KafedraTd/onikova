"""Collapsible program navigation sidebar with Material-style icons."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from client.widgets.material_icons import icon as material_icon


class _NavItem(QFrame):
    activated = Signal(object)

    def __init__(self, title: str, icon_name: str, parent=None):
        super().__init__(parent)
        self.title = title
        self.icon_name = icon_name
        self._selected = False
        self._collapsed = False
        self.setObjectName("sidebarItem")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(22, 22)
        self.icon_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.text_lbl = QLabel(title)
        self.text_lbl.setObjectName("sidebarItemText")

        self._lay = QHBoxLayout(self)
        self._lay.setContentsMargins(10, 8, 10, 8)
        self._lay.setSpacing(10)
        self._lay.addWidget(self.icon_lbl, 0, Qt.AlignmentFlag.AlignVCenter)
        self._lay.addWidget(self.text_lbl, 1)
        self._refresh_icon()

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.activated.emit(self)
        super().mousePressEvent(event)

    def set_selected(self, selected: bool) -> None:
        self._selected = selected
        self.setObjectName("sidebarItemSelected" if selected else "sidebarItem")
        self.style().unpolish(self)
        self.style().polish(self)
        self._refresh_icon()

    def set_collapsed(self, collapsed: bool) -> None:
        self._collapsed = collapsed
        self.text_lbl.setVisible(not collapsed)
        self.setToolTip(self.title if collapsed else "")
        if collapsed:
            self._lay.setContentsMargins(0, 6, 0, 6)
            self._lay.setSpacing(0)
            self._lay.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        else:
            self._lay.setContentsMargins(10, 8, 10, 8)
            self._lay.setSpacing(10)
            self._lay.setAlignment(Qt.AlignmentFlag.AlignVCenter)
        self._refresh_icon()

    def _refresh_icon(self) -> None:
        color = "#1e40af" if self._selected else "#64748b"
        self.icon_lbl.setPixmap(material_icon(self.icon_name, color=color, size=20).pixmap(20, 20))


class CollapsibleSidebar(QWidget):
    """Left navigation: expandable labels, icons-only when collapsed."""

    currentRowChanged = Signal(int)

    EXPANDED_W = 200
    COLLAPSED_W = 48

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("collapsibleSidebar")
        self._items: list[_NavItem] = []
        self._current = -1
        self._collapsed = False
        self._has_secondary = False
        self._sep_wrap: QWidget | None = None

        self.title = QLabel("Разделы")
        self.title.setObjectName("pageSubtitle")

        self.toggle_btn = QToolButton()
        self.toggle_btn.setObjectName("sidebarToggle")
        self.toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_btn.setAutoRaise(True)
        self.toggle_btn.clicked.connect(self.toggle_collapsed)
        self._sync_toggle_icon()

        self.head = QHBoxLayout()
        self.head.setContentsMargins(0, 0, 0, 0)
        self.head.setSpacing(4)
        self.head.addWidget(self.title, 1)
        self.head.addWidget(self.toggle_btn, 0, Qt.AlignmentFlag.AlignRight)

        self.items_host = QWidget()
        self.items_lay = QVBoxLayout(self.items_host)
        self.items_lay.setContentsMargins(4, 4, 4, 4)
        self.items_lay.setSpacing(2)
        self.items_lay.addStretch(1)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(self.items_host)

        self.panel = QFrame()
        self.panel.setObjectName("sidebarPanel")
        self.panel_lay = QVBoxLayout(self.panel)
        self.panel_lay.setContentsMargins(4, 4, 4, 4)
        self.panel_lay.addWidget(scroll)

        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(12, 12, 8, 12)
        self.root.setSpacing(8)
        self.root.addLayout(self.head)
        self.root.addWidget(self.panel, 1)

        self.setFixedWidth(self.EXPANDED_W)

    def count(self) -> int:
        return len(self._items)

    def currentRow(self) -> int:
        return self._current

    def setCurrentRow(self, row: int) -> None:
        if row < 0 or row >= len(self._items):
            return
        if row == self._current:
            return
        self._current = row
        for i, item in enumerate(self._items):
            item.set_selected(i == row)
        self.currentRowChanged.emit(row)

    def add_item(self, title: str, icon_name: str = "folder", *, secondary: bool = False) -> int:
        if secondary and not self._has_secondary:
            self._insert_separator()
            self._has_secondary = True
        item = _NavItem(title, icon_name)
        item.set_collapsed(self._collapsed)
        item.activated.connect(self._on_item_activated)
        self.items_lay.insertWidget(self.items_lay.count() - 1, item)
        self._items.append(item)
        return len(self._items) - 1

    def _insert_separator(self) -> None:
        sep = QFrame()
        sep.setObjectName("sidebarSeparator")
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setFixedHeight(3)
        wrap = QWidget()
        self._sep_wrap = wrap
        self._sep_lay = QVBoxLayout(wrap)
        self._sep_lay.setContentsMargins(10, 10, 10, 10)
        self._sep_lay.addWidget(sep)
        self.items_lay.insertWidget(self.items_lay.count() - 1, wrap)

    def _on_item_activated(self, item: _NavItem) -> None:
        try:
            idx = self._items.index(item)
        except ValueError:
            return
        self.setCurrentRow(idx)

    def toggle_collapsed(self) -> None:
        self.set_collapsed(not self._collapsed)

    def set_collapsed(self, collapsed: bool) -> None:
        self._collapsed = collapsed
        self.title.setVisible(not collapsed)
        self.setFixedWidth(self.COLLAPSED_W if collapsed else self.EXPANDED_W)
        if collapsed:
            self.root.setContentsMargins(2, 12, 2, 12)
            self.panel_lay.setContentsMargins(0, 2, 0, 2)
            self.items_lay.setContentsMargins(0, 2, 0, 2)
            if self._sep_wrap is not None:
                self._sep_lay.setContentsMargins(4, 8, 4, 8)
            self.head.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        else:
            self.root.setContentsMargins(12, 12, 8, 12)
            self.panel_lay.setContentsMargins(4, 4, 4, 4)
            self.items_lay.setContentsMargins(4, 4, 4, 4)
            if self._sep_wrap is not None:
                self._sep_lay.setContentsMargins(10, 10, 10, 10)
        for item in self._items:
            item.set_collapsed(collapsed)
        self._sync_toggle_icon()

    def _sync_toggle_icon(self) -> None:
        name = "chevron_right" if self._collapsed else "chevron_left"
        self.toggle_btn.setIcon(material_icon(name, color="#64748b", size=18))
        self.toggle_btn.setToolTip("Развернуть" if self._collapsed else "Свернуть")
