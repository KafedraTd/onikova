"""Searchable lookup: inline suggestions under the field (not a separate window).

Отдельные Qt.Popup/Tool ломают либо мышь в модальном диалоге, либо фокус при вводе.
Список — обычный дочерний виджет под полем: виден только когда есть варианты.
"""

from __future__ import annotations

from typing import Callable, Optional

from PySide6.QtCore import QEvent, QPoint, Qt, Signal, QTimer
from PySide6.QtGui import QKeyEvent, QMouseEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

_MAX_VISIBLE = 5


class LookupLineEdit(QWidget):
    """Editable field with expandable suggestion list; stores selected record id."""

    item_chosen = Signal(object)  # full option dict
    text_edited = Signal(str)

    def __init__(
        self,
        parent=None,
        *,
        display_key: str = "name",
        id_key: str = "id",
        label_fn: Optional[Callable[[dict], str]] = None,
        placeholder: str = "",
    ):
        super().__init__(parent)
        self.display_key = display_key
        self.id_key = id_key
        self.label_fn = label_fn
        self._options: list[dict] = []
        self._selected_id: Optional[int] = None
        self._suppress = False
        self._list_nav_active = False
        self._app_filter_installed = False

        self.edit = QLineEdit()
        if placeholder:
            self.edit.setPlaceholderText(placeholder)
        else:
            self.edit.setPlaceholderText("Начните ввод или ▼")
        self.edit.textEdited.connect(self._on_text_edited)

        self.btn = QToolButton()
        self.btn.setText("▼")
        self.btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn.setFixedWidth(28)
        self.btn.clicked.connect(self._toggle_all)

        field_row = QWidget()
        fr = QHBoxLayout(field_row)
        fr.setContentsMargins(0, 0, 0, 0)
        fr.setSpacing(0)
        fr.addWidget(self.edit, 1)
        fr.addWidget(self.btn)

        self.panel = QFrame()
        self.panel.setObjectName("lookupPopup")
        self.panel.setFrameShape(QFrame.Shape.StyledPanel)
        self.panel.hide()

        self.list = QListWidget(self.panel)
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.list.setUniformItemSizes(True)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setMouseTracking(True)
        self.list.itemPressed.connect(self._on_item_clicked)
        self.list.installEventFilter(self)
        self.list.viewport().installEventFilter(self)
        self.edit.installEventFilter(self)

        pl = QVBoxLayout(self.panel)
        pl.setContentsMargins(0, 0, 0, 0)
        pl.setSpacing(0)
        pl.addWidget(self.list)

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(2)
        root.addWidget(field_row)
        root.addWidget(self.panel)

        self._filter_timer = QTimer(self)
        self._filter_timer.setSingleShot(True)
        self._filter_timer.setInterval(80)
        self._filter_timer.timeout.connect(lambda: self._show_filtered(keep_edit_focus=True))

    def set_options(self, options: list[dict]) -> None:
        self._options = list(options or [])

    def selected_id(self) -> Optional[int]:
        return self._selected_id

    def set_selected_id(self, item_id: Optional[int], text: str = "") -> None:
        self._selected_id = int(item_id) if item_id is not None else None
        self._suppress = True
        self.edit.setText(text or "")
        self._suppress = False

    def text(self) -> str:
        return self.edit.text()

    def setText(self, text: str) -> None:  # noqa: N802
        self._suppress = True
        self.edit.setText(text or "")
        self._suppress = False

    def clear(self) -> None:
        self._selected_id = None
        self._suppress = True
        self.edit.clear()
        self._suppress = False
        self._hide_panel()

    def _label(self, row: dict) -> str:
        if self.label_fn:
            return self.label_fn(row)
        return str(row.get(self.display_key) or "")

    def _matches(self, row: dict, needle: str) -> bool:
        if not needle:
            return True
        n = needle.lower()
        for k, v in row.items():
            if k in ("created_at", "updated_at", "password_hash"):
                continue
            if n in str(v or "").lower():
                return True
        return False

    def _on_text_edited(self, text: str) -> None:
        if self._suppress:
            return
        self._selected_id = None
        self._list_nav_active = False
        self.text_edited.emit(text)
        self._filter_timer.start()

    def _toggle_all(self) -> None:
        if self.panel.isVisible():
            self._hide_panel()
            self.edit.setFocus(Qt.FocusReason.OtherFocusReason)
            return
        self._show_filtered(keep_edit_focus=True, force_all=True)

    def _show_filtered(self, *, keep_edit_focus: bool = True, force_all: bool = False) -> None:
        needle = "" if force_all else self.edit.text().strip()
        prev_row = self.list.currentRow()
        self.list.clear()
        for row in self._options:
            if not self._matches(row, needle):
                continue
            item = QListWidgetItem(self._label(row))
            item.setData(Qt.ItemDataRole.UserRole, row)
            self.list.addItem(item)
        if self.list.count() == 0:
            self._hide_panel()
            return
        if 0 <= prev_row < self.list.count():
            self.list.setCurrentRow(prev_row)
        else:
            self.list.setCurrentRow(0)
        self._fit_panel_height()
        self.panel.show()
        self._ensure_app_filter(True)
        if keep_edit_focus and not self._list_nav_active:
            self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            self.edit.setFocus(Qt.FocusReason.OtherFocusReason)
        elif self._list_nav_active:
            self.list.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
            self.list.setFocus(Qt.FocusReason.OtherFocusReason)

    def _row_height(self) -> int:
        if self.list.count() > 0:
            h = self.list.sizeHintForRow(0)
            if h > 0:
                return h
        return max(22, self.list.fontMetrics().height() + 10)

    def _fit_panel_height(self) -> None:
        count = self.list.count()
        visible = min(count, _MAX_VISIBLE)
        row_h = self._row_height()
        frame = self.list.frameWidth() * 2
        height = row_h * visible + frame
        self.panel.setFixedHeight(height)
        if count > _MAX_VISIBLE:
            self.list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        else:
            self.list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def _choose(self, row: dict) -> None:
        self._selected_id = row.get(self.id_key)
        if self._selected_id is not None:
            self._selected_id = int(self._selected_id)
        self._suppress = True
        self.edit.setText(self._label(row))
        self._suppress = False
        self._list_nav_active = False
        self._hide_panel()
        self.edit.setFocus(Qt.FocusReason.OtherFocusReason)
        self.item_chosen.emit(row)

    def _on_item_clicked(self, item: QListWidgetItem) -> None:
        row = item.data(Qt.ItemDataRole.UserRole)
        if isinstance(row, dict):
            self._choose(row)

    def _pick_at(self, viewport_pos: QPoint) -> bool:
        item = self.list.itemAt(viewport_pos)
        if item is None:
            return False
        self._on_item_clicked(item)
        return True

    def _hide_panel(self) -> None:
        self._list_nav_active = False
        self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.panel.hide()
        self._ensure_app_filter(False)

    def _ensure_app_filter(self, enabled: bool) -> None:
        app = QApplication.instance()
        if app is None:
            return
        if enabled and not self._app_filter_installed:
            app.installEventFilter(self)
            self._app_filter_installed = True
        elif not enabled and self._app_filter_installed and not self.panel.isVisible():
            app.removeEventFilter(self)
            self._app_filter_installed = False

    def _is_under_lookup(self, global_pos: QPoint) -> bool:
        w = QApplication.widgetAt(global_pos)
        while w is not None:
            if w is self or w is self.panel or w is self.list or w is self.btn or w is self.edit:
                return True
            w = w.parentWidget()
        return False

    def _focus_list(self) -> None:
        if not self.panel.isVisible() or self.list.count() == 0:
            return
        self._list_nav_active = True
        if self.list.currentRow() < 0:
            self.list.setCurrentRow(0)
        self.list.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.list.setFocus(Qt.FocusReason.OtherFocusReason)

    def _move_selection(self, delta: int) -> None:
        if not self.panel.isVisible() or self.list.count() == 0:
            return
        row = self.list.currentRow()
        if row < 0:
            row = 0
        else:
            row = max(0, min(self.list.count() - 1, row + delta))
        self.list.setCurrentRow(row)
        item = self.list.item(row)
        if item is not None:
            self.list.scrollToItem(item)

    def eventFilter(self, obj, event) -> bool:
        try:
            et = event.type()
        except RuntimeError:
            return False

        if (
            self._app_filter_installed
            and self.panel.isVisible()
            and et == QEvent.Type.MouseButtonPress
            and isinstance(event, QMouseEvent)
        ):
            if not self._is_under_lookup(event.globalPosition().toPoint()):
                self._hide_panel()
                return False

        if obj is self.list.viewport() and et == QEvent.Type.MouseButtonRelease:
            if isinstance(event, QMouseEvent) and event.button() == Qt.MouseButton.LeftButton:
                if self._pick_at(event.position().toPoint()):
                    return True

        if obj is self.edit and et == QEvent.Type.KeyPress:
            assert isinstance(event, QKeyEvent)
            if event.key() == Qt.Key.Key_Down:
                if not self.panel.isVisible():
                    self._show_filtered(keep_edit_focus=False)
                if self.list.count() == 0:
                    return True
                if not self._list_nav_active:
                    self._focus_list()
                else:
                    self._move_selection(1)
                return True
            if event.key() == Qt.Key.Key_Up and self.panel.isVisible():
                if not self._list_nav_active:
                    self._focus_list()
                self._move_selection(-1)
                return True
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                if self.panel.isVisible() and self.list.currentItem():
                    self._on_item_clicked(self.list.currentItem())
                    return True
            if event.key() == Qt.Key.Key_Escape:
                if self.panel.isVisible():
                    self._hide_panel()
                    return True

        if obj is self.list and et == QEvent.Type.KeyPress:
            assert isinstance(event, QKeyEvent)
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                if self.list.currentItem():
                    self._on_item_clicked(self.list.currentItem())
                return True
            if event.key() == Qt.Key.Key_Escape:
                self._hide_panel()
                self.edit.setFocus(Qt.FocusReason.OtherFocusReason)
                return True
            if event.key() == Qt.Key.Key_Down:
                self._move_selection(1)
                return True
            if event.key() == Qt.Key.Key_Up:
                row = self.list.currentRow()
                if row <= 0:
                    self._list_nav_active = False
                    self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                    self.edit.setFocus(Qt.FocusReason.OtherFocusReason)
                else:
                    self._move_selection(-1)
                return True
            if event.text() and event.text().isprintable():
                self._list_nav_active = False
                self.list.setFocusPolicy(Qt.FocusPolicy.NoFocus)
                self.edit.setFocus(Qt.FocusReason.OtherFocusReason)
                self.edit.insert(event.text())
                return True

        if obj is self.edit and et == QEvent.Type.FocusOut:
            QTimer.singleShot(0, self._hide_if_focus_left)

        return super().eventFilter(obj, event)

    def _hide_if_focus_left(self) -> None:
        if not self.panel.isVisible():
            return
        fw = QApplication.focusWidget()
        if fw is None:
            return
        if fw is self.edit or fw is self.list or self.isAncestorOf(fw) or self.panel.isAncestorOf(fw):
            return
        self._hide_panel()
