from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Optional, Union

from PySide6.QtCore import QPoint, QRect, Qt, QTimer, Signal
from PySide6.QtGui import QColor, QFontMetrics, QPainter
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMenu,
    QPushButton,
    QStyle,
    QStyleOptionHeader,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from client.widgets.column_filter import StatusBadgeDelegate, compare_numeric, make_filter_menu
from client.widgets.material_icons import paint_icon

ColumnInput = Union[tuple[str, str], dict[str, Any]]
FilterState = Optional[dict[str, Any]]  # {"values": set|None, "numeric": (op, float)|None}


def format_cell(value: Any, *, date_only: bool = False) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "Да" if value else "Нет"
    if isinstance(value, (float, Decimal)):
        return f"{float(value):,.2f}".replace(",", " ")
    if isinstance(value, datetime):
        if date_only:
            return value.strftime("%d.%m.%Y")
        return value.strftime("%d.%m.%Y %H:%M")
    if isinstance(value, date):
        return value.strftime("%d.%m.%Y")
    if date_only and isinstance(value, str):
        text = value.strip()
        if not text:
            return ""
        raw = text[:10] if len(text) >= 10 and text[4] == "-" else text
        for fmt in ("%Y-%m-%d", "%d.%m.%Y"):
            try:
                return datetime.strptime(raw if fmt.startswith("%Y") else text, fmt).strftime("%d.%m.%Y")
            except ValueError:
                continue
        try:
            return datetime.fromisoformat(text.replace("Z", "+00:00")).strftime("%d.%m.%Y")
        except ValueError:
            return text
    return str(value)


def _normalize_columns(columns: list[ColumnInput]) -> list[dict[str, Any]]:
    result = []
    for col in columns:
        if isinstance(col, tuple):
            key, label = col
            result.append(
                {
                    "key": key,
                    "label": label,
                    "tooltip": "",
                    "date_only": False,
                    "equal_group": None,
                    "fit_content": True,
                    "stretch": False,
                    "width_ratio_to_group": None,
                    "badge_status": False,
                    "numeric": False,
                    "align": "left",
                }
            )
        else:
            result.append(
                {
                    "key": col["key"],
                    "label": col["label"],
                    "tooltip": col.get("tooltip") or "",
                    "date_only": bool(col.get("date_only")),
                    "equal_group": col.get("equal_group"),
                    "fit_content": col.get("fit_content", True),
                    "stretch": bool(col.get("stretch")),
                    "width_ratio_to_group": col.get("width_ratio_to_group"),
                    "badge_status": bool(col.get("badge_status")),
                    "numeric": bool(col.get("numeric")),
                    "align": col.get("align") or "left",
                }
            )
    return result


def _draw_filter_alt(painter: QPainter, rect: QRect, color: QColor) -> None:
    paint_icon(painter, "filter_alt", rect, color)


class FilterLineEdit(QLineEdit):
    """Поиск с крестиком сразу после текста (~15px), на всю высоту поля."""

    cleared = Signal()

    def __init__(self, placeholder: str = "Поиск...", parent=None):
        super().__init__(parent)
        self.setPlaceholderText(placeholder)
        self.clear_btn = QToolButton(self)
        self.clear_btn.setText("✕")
        self.clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clear_btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.clear_btn.setStyleSheet(
            """
            QToolButton {
                border: none;
                background: transparent;
                color: #64748b;
                font-size: 16px;
                font-weight: 700;
                padding: 0;
                margin: 0;
            }
            QToolButton:hover { color: #0f172a; background: #e2e8f0; }
            """
        )
        self.clear_btn.hide()
        self.clear_btn.clicked.connect(self._clear)
        self.textChanged.connect(self._on_text)
        self.setClearButtonEnabled(False)
        self._btn_w = 28

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._reposition_clear()

    def _on_text(self, text: str) -> None:
        self.clear_btn.setVisible(bool(text))
        self._reposition_clear()

    def _reposition_clear(self) -> None:
        if not self.text():
            self.clear_btn.hide()
            self.setTextMargins(0, 0, 0, 0)
            return
        self.clear_btn.show()
        h = max(self.height(), 1)
        btn_w = self._btn_w
        self.clear_btn.setFixedSize(btn_w, h)

        # позиция курсора в конце текста → после последней буквы
        old_pos = self.cursorPosition()
        self.setCursorPosition(len(self.text()))
        cr = self.cursorRect()
        self.setCursorPosition(old_pos)

        gap = 15
        x = cr.right() + gap
        max_x = self.width() - btn_w - 2
        if x > max_x:
            x = max_x
        # не уезжать левее начала текста
        x = max(x, self.contentsRect().left())
        self.clear_btn.move(int(x), 0)

        # запас справа, чтобы длинный текст не заезжал под кнопку у края
        right_margin = btn_w + 4 if x >= max_x - 1 else 0
        self.setTextMargins(0, 0, right_margin, 0)

    def _clear(self) -> None:
        self.clear()
        self.cleared.emit()


class ExcelFilterHeader(QHeaderView):
    """Header with Material filter_alt icon; hover-only when inactive."""

    filter_clicked = Signal(int)
    sort_clicked = Signal(int)

    def __init__(self, orientation, parent=None):
        super().__init__(orientation, parent)
        self.setSectionsClickable(True)
        self.setHighlightSections(True)
        self.setMouseTracking(True)
        self._filtered_cols: set[int] = set()
        self._hover_col: int = -1
        self._icon_w = 18

    def set_filtered(self, col: int, active: bool) -> None:
        if active:
            self._filtered_cols.add(col)
        else:
            self._filtered_cols.discard(col)
        self.viewport().update()

    def _icon_visible(self, logical_index: int) -> bool:
        return logical_index in self._filtered_cols or logical_index == self._hover_col

    def _icon_rect(self, section_rect: QRect) -> QRect:
        return QRect(
            section_rect.right() - self._icon_w - 6,
            section_rect.center().y() - self._icon_w // 2,
            self._icon_w,
            self._icon_w,
        )

    def mouseMoveEvent(self, event):
        idx = self.logicalIndexAt(event.pos())
        if idx != self._hover_col:
            self._hover_col = idx
            self.viewport().update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event):
        self._hover_col = -1
        self.viewport().update()
        super().leaveEvent(event)

    def _near_resize_edge(self, pos) -> bool:
        """Край секции — зона перетаскивания ширины (как в Excel)."""
        idx = self.logicalIndexAt(pos)
        if idx < 0:
            return False
        margin = max(4, self.style().pixelMetric(QStyle.PixelMetric.PM_HeaderGripMargin, None, self))
        x = pos.x()
        left = self.sectionViewportPosition(idx)
        right = left + self.sectionSize(idx)
        if x >= right - margin:
            return True
        if idx > 0 and x <= left + margin:
            return True
        return False

    def mousePressEvent(self, event):
        if self._near_resize_edge(event.pos()):
            return super().mousePressEvent(event)
        idx = self.logicalIndexAt(event.pos())
        if idx < 0:
            return super().mousePressEvent(event)
        section_x = self.sectionViewportPosition(idx)
        width = self.sectionSize(idx)
        section_rect = QRect(section_x, 0, width, self.height())
        if self._icon_visible(idx) and self._icon_rect(section_rect).contains(event.pos()):
            self.filter_clicked.emit(idx)
            event.accept()
            return
        self.sort_clicked.emit(idx)
        event.accept()

    def mouseReleaseEvent(self, event):
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event):
        # Двойной клик по границе — авто-ширина по содержимому (Excel)
        if self._near_resize_edge(event.pos()):
            return super().mouseDoubleClickEvent(event)
        super().mouseDoubleClickEvent(event)

    def paintSection(self, painter: QPainter, rect: QRect, logicalIndex: int) -> None:
        opt = QStyleOptionHeader()
        self.initStyleOption(opt)
        opt.rect = rect
        opt.section = logicalIndex
        opt.text = self.model().headerData(logicalIndex, self.orientation(), Qt.ItemDataRole.DisplayRole) or ""
        opt.textAlignment = Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        # leave room for icon when visible
        if self._icon_visible(logicalIndex):
            opt.rect = rect.adjusted(0, 0, -(self._icon_w + 8), 0)
        self.style().drawControl(QStyle.ControlElement.CE_Header, opt, painter, self)

        if not self._icon_visible(logicalIndex):
            return
        active = logicalIndex in self._filtered_cols
        color = QColor("#2563eb" if active else "#64748b")
        _draw_filter_alt(painter, self._icon_rect(rect), color)


class DataTableWidget(QWidget):
    row_selected = Signal(dict)
    row_double_clicked = Signal(dict)
    filter_requested = Signal()
    sort_changed = Signal(str, str)
    create_clicked = Signal()
    visible_rows_changed = Signal(list)
    delete_requested = Signal(dict)

    def __init__(self, parent=None, *, show_create: bool = False):
        super().__init__(parent)
        self.column_specs: list[dict[str, Any]] = []
        self.columns: list[tuple[str, str]] = []
        self.rows: list[dict] = []
        self.visible_rows: list[dict] = []
        self._sort_key = ""
        self._sort_dir = "desc"
        self._col_filters: dict[str, FilterState] = {}
        self._ctx_delete_enabled = False

        self.search = FilterLineEdit("Текстовый фильтр по всем столбцам...")
        self.reset_btn = QPushButton("Сбросить фильтры")
        self.reset_btn.clicked.connect(self.reset_filters)
        self.create_btn = QPushButton("Создать")
        self.create_btn.setObjectName("primaryButton")
        self.create_btn.clicked.connect(self.create_clicked.emit)
        self.create_btn.setVisible(show_create)

        top = QHBoxLayout()
        top.addWidget(self.search, 1)
        top.addWidget(self.reset_btn)
        top.addWidget(self.create_btn)

        self.table = QTableWidget()
        self.table.setAlternatingRowColors(True)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSortingEnabled(False)
        self.table.setHorizontalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self._on_context_menu)
        self._header = ExcelFilterHeader(Qt.Orientation.Horizontal, self.table)
        self.table.setHorizontalHeader(self._header)
        self._header.setStretchLastSection(False)
        self._header.setSectionsMovable(False)
        self._header.setMinimumSectionSize(40)
        self._header.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
        self._header.setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self._header.filter_clicked.connect(self._open_column_filter)
        self._header.sort_clicked.connect(self._on_header_sort)
        self.table.verticalHeader().setVisible(False)
        self.table.itemSelectionChanged.connect(self._on_select)
        self.table.cellDoubleClicked.connect(self._on_dbl)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(top)
        layout.addWidget(self.table)

        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(250)
        self._search_timer.timeout.connect(self.filter_requested.emit)
        self.search.textChanged.connect(self._on_search_text)

    def _on_search_text(self, _text: str) -> None:
        self._search_timer.start()

    def set_show_create(self, visible: bool) -> None:
        self.create_btn.setVisible(visible)

    def set_context_delete_enabled(self, enabled: bool) -> None:
        self._ctx_delete_enabled = bool(enabled)

    def _on_context_menu(self, pos) -> None:
        if not self._ctx_delete_enabled:
            return
        index = self.table.indexAt(pos)
        if not index.isValid():
            return
        self.table.selectRow(index.row())
        row = self.selected_row()
        if not row:
            return
        menu = QMenu(self)
        action = menu.addAction("Удалить запись")
        chosen = menu.exec(self.table.viewport().mapToGlobal(pos))
        if chosen is action:
            self.delete_requested.emit(row)

    def set_columns(self, columns: list[ColumnInput]) -> None:
        self.column_specs = _normalize_columns(columns)
        self.columns = [(c["key"], c["label"]) for c in self.column_specs]
        self._col_filters = {c["key"]: None for c in self.column_specs}
        self.table.setColumnCount(len(self.column_specs))
        self.table.setHorizontalHeaderLabels([c["label"] for c in self.column_specs])
        for i, spec in enumerate(self.column_specs):
            item = self.table.horizontalHeaderItem(i)
            tip = "Нажмите для сортировки · наведите для фильтра"
            if item:
                item.setToolTip((spec["tooltip"] + "\n" if spec["tooltip"] else "") + tip)

    def set_rows(self, rows: list[dict]) -> None:
        self.rows = rows
        self._apply_client_filters()

    def _display_value(self, row: dict, spec: dict) -> str:
        return format_cell(row.get(spec["key"]), date_only=spec["date_only"])

    def _filter_active(self, state: FilterState) -> bool:
        return state is not None

    def _row_matches_column(self, row: dict, spec: dict, state: FilterState) -> bool:
        if state is None:
            return True
        values = state.get("values")
        numeric = state.get("numeric")
        if values is not None:
            if self._display_value(row, spec) not in values:
                return False
        if numeric is not None:
            op, threshold = numeric
            raw = row.get(spec["key"])
            try:
                num = float(raw)
            except (TypeError, ValueError):
                return False
            if not compare_numeric(num, op, float(threshold)):
                return False
        return True

    def _rows_for_column_choices(self, exclude_key: str) -> list[dict]:
        """Rows visible under other columns' filters (Excel cascading)."""
        result = []
        for row in self.rows:
            ok = True
            for spec in self.column_specs:
                key = spec["key"]
                if key == exclude_key:
                    continue
                if not self._row_matches_column(row, spec, self._col_filters.get(key)):
                    ok = False
                    break
            if ok:
                result.append(row)
        return result

    def _apply_client_filters(self) -> None:
        visible = []
        for row in self.rows:
            ok = True
            for spec in self.column_specs:
                if not self._row_matches_column(row, spec, self._col_filters.get(spec["key"])):
                    ok = False
                    break
            if ok:
                visible.append(row)
        self.visible_rows = visible
        self._render_rows(visible)
        self.visible_rows_changed.emit(visible)

    def _align_flag(self, align: str) -> Qt.AlignmentFlag:
        if align == "center":
            return Qt.AlignmentFlag.AlignCenter
        if align == "right":
            return Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        return Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter

    def _render_rows(self, rows: list[dict]) -> None:
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, spec in enumerate(self.column_specs):
                text = self._display_value(row, spec)
                item = QTableWidgetItem(text)
                item.setData(Qt.ItemDataRole.UserRole, row)
                item.setData(Qt.ItemDataRole.UserRole + 1, row.get(spec["key"]))
                align = spec.get("align") or "left"
                if spec["date_only"] and text:
                    align = "center"
                if spec.get("badge_status"):
                    align = "center"
                item.setTextAlignment(self._align_flag(align))
                self.table.setItem(r, c, item)
        self._apply_column_widths()
        for i, spec in enumerate(self.column_specs):
            self._header.set_filtered(i, self._filter_active(self._col_filters.get(spec["key"])))
            if spec.get("badge_status"):
                self.table.setItemDelegateForColumn(i, StatusBadgeDelegate(self.table))

    def _apply_column_widths(self) -> None:
        if not self.column_specs:
            return
        header = self.table.horizontalHeader()
        self.table.resizeColumnsToContents()

        groups: dict[str, list[int]] = {}
        for i, spec in enumerate(self.column_specs):
            group = spec.get("equal_group")
            if group:
                groups.setdefault(group, []).append(i)

        metrics = QFontMetrics(self.table.font())
        pad = 28
        widths = [self.table.columnWidth(i) for i in range(len(self.column_specs))]
        group_widths: dict[str, int] = {}
        for group, indexes in groups.items():
            width = 0
            for i in indexes:
                label = self.column_specs[i]["label"]
                width = max(width, metrics.horizontalAdvance(label) + pad)
                width = max(width, metrics.horizontalAdvance("99.99.9999") + pad)
                width = max(width, widths[i])
            group_widths[group] = width
            for i in indexes:
                widths[i] = width

        for i, spec in enumerate(self.column_specs):
            ratio = spec.get("width_ratio_to_group")
            if ratio:
                group_name, factor = ratio
                base = group_widths.get(group_name)
                if base:
                    widths[i] = int(base * float(factor))

        # Все колонки Interactive — пользователь тянет границы как в Excel
        for i, w in enumerate(widths):
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.Interactive)
            self.table.setColumnWidth(i, max(40, w))

        # Растягиваемые колонки делят оставшуюся ширину viewport
        stretch_idxs = [i for i, spec in enumerate(self.column_specs) if spec.get("stretch")]
        if stretch_idxs:
            used = sum(self.table.columnWidth(i) for i in range(len(self.column_specs)))
            viewport_w = max(self.table.viewport().width(), self.table.width())
            remaining = viewport_w - used - 4
            if remaining > 0:
                add = remaining // len(stretch_idxs)
                rem = remaining % len(stretch_idxs)
                for j, i in enumerate(stretch_idxs):
                    extra = add + (1 if j < rem else 0)
                    self.table.setColumnWidth(i, self.table.columnWidth(i) + extra)

    def selected_row(self) -> Optional[dict]:
        items = self.table.selectedItems()
        if not items:
            return None
        return items[0].data(Qt.ItemDataRole.UserRole)

    def get_text_filter(self) -> str:
        return self.search.text().strip()

    def get_column_filters(self) -> dict[str, str]:
        return {}

    def reset_filters(self) -> None:
        self.search.clear()
        self._col_filters = {c["key"]: None for c in self.column_specs}
        for i in range(len(self.column_specs)):
            self._header.set_filtered(i, False)
        self.filter_requested.emit()
        self._apply_client_filters()

    def _open_column_filter(self, section: int) -> None:
        if section < 0 or section >= len(self.column_specs):
            return
        spec = self.column_specs[section]
        key = spec["key"]
        source_rows = self._rows_for_column_choices(key)
        values = [self._display_value(row, spec) for row in source_rows]
        previous = self._col_filters.get(key)
        selected = previous.get("values") if previous else None
        numeric_filter = previous.get("numeric") if previous else None

        def on_apply(sel):
            self._col_filters[key] = sel
            self._header.set_filtered(section, sel is not None)
            self._apply_client_filters()

        def on_preview(sel):
            self._col_filters[key] = sel
            self._header.set_filtered(section, sel is not None)
            self._apply_client_filters()

        menu = make_filter_menu(
            self,
            values,
            selected,
            on_apply,
            numeric=bool(spec.get("numeric")),
            numeric_filter=numeric_filter,
            date_search=bool(spec.get("date_only")),
            on_preview=on_preview if spec.get("numeric") else None,
            previous_state=previous,
        )
        header = self.table.horizontalHeader()
        x = header.sectionViewportPosition(section)
        menu.exec(header.mapToGlobal(QPoint(x, header.height())))

    def _on_select(self) -> None:
        row = self.selected_row()
        if row:
            self.row_selected.emit(row)

    def _on_dbl(self, _r, _c) -> None:
        row = self.selected_row()
        if row:
            self.row_double_clicked.emit(row)

    def _on_header_sort(self, section: int) -> None:
        if section < 0 or section >= len(self.columns):
            return
        key = self.columns[section][0]
        if self._sort_key == key:
            self._sort_dir = "asc" if self._sort_dir == "desc" else "desc"
        else:
            self._sort_key = key
            self._sort_dir = "asc"
        self.sort_changed.emit(self._sort_key, self._sort_dir)

    @property
    def sort_key(self) -> str:
        return self._sort_key

    @property
    def sort_dir(self) -> str:
        return self._sort_dir
