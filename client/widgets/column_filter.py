from __future__ import annotations

from PySide6.QtCore import QRect, Qt, Signal
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QPushButton,
    QStyle,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QVBoxLayout,
    QWidget,
    QWidgetAction,
)

NUMERIC_OPS = [
    ("gt", "Больше"),
    ("gte", "Больше или равно"),
    ("lt", "Меньше"),
    ("lte", "Меньше или равно"),
]


def compare_numeric(value: float, op: str, threshold: float) -> bool:
    if op == "gt":
        return value > threshold
    if op == "gte":
        return value >= threshold
    if op == "lt":
        return value < threshold
    if op == "lte":
        return value <= threshold
    return True


def format_date_digits(digits: str) -> str:
    """22012026 → 22.01.2026 (по мере ввода)."""
    d = "".join(c for c in digits if c.isdigit())[:8]
    if len(d) <= 2:
        return d
    if len(d) <= 4:
        return f"{d[:2]}.{d[2:]}"
    return f"{d[:2]}.{d[2:4]}.{d[4:]}"


class DateSearchLineEdit(QLineEdit):
    """Поиск по датам: цифры автоматически с точками дд.мм.гггг."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setPlaceholderText("Найти значение...")
        self._busy = False
        self.textEdited.connect(self._on_edited)

    def _on_edited(self, text: str) -> None:
        if self._busy:
            return
        formatted = format_date_digits(text)
        if formatted == text:
            return
        self._busy = True
        self.setText(formatted)
        self.setCursorPosition(len(formatted))
        self._busy = False


class ColumnFilterPopup(QWidget):
    """Excel-like: optional numeric compare + search + unique values checklist."""

    applied = Signal(object)  # None | {"values", "numeric"}
    preview_changed = Signal(object)  # live preview while editing numeric

    def __init__(
        self,
        values: list[str],
        selected: set[str] | None,
        parent=None,
        *,
        numeric: bool = False,
        numeric_filter: tuple[str, float] | None = None,
        date_search: bool = False,
    ):
        super().__init__(parent)
        self.setMinimumWidth(280)
        self.setMinimumHeight(320)
        self._numeric_enabled = numeric
        self._date_search = date_search
        self._all_values = sorted(
            {(v if v is not None else "") for v in values},
            key=lambda x: (x == "", self._sort_key(x)),
        )
        self.search: QLineEdit = DateSearchLineEdit() if date_search else QLineEdit()
        if not date_search:
            self.search.setPlaceholderText("Найти значение...")
        self.list = QListWidget()
        self.btn_all = QPushButton("Выделить всё")
        self.btn_none = QPushButton("Снять всё")
        self.btn_ok = QPushButton("Применить")
        self.btn_ok.setObjectName("primaryButton")
        self.btn_clear = QPushButton("Сбросить")

        self.op_combo = QComboBox()
        for key, label in NUMERIC_OPS:
            self.op_combo.addItem(label, key)
        self.num_edit = QLineEdit()
        self.num_edit.setPlaceholderText("Число")
        self.num_edit.setMinimumWidth(90)

        if numeric_filter:
            op, num = numeric_filter
            idx = self.op_combo.findData(op)
            if idx >= 0:
                self.op_combo.setCurrentIndex(idx)
            text = str(int(num)) if float(num).is_integer() else str(num)
            self.num_edit.setText(text)

        self.btn_all.clicked.connect(self._select_all)
        self.btn_none.clicked.connect(self._select_none)
        self.btn_ok.clicked.connect(self._apply)
        self.btn_clear.clicked.connect(self._clear)
        self.search.textChanged.connect(self._rebuild)
        self.search.returnPressed.connect(self._apply)
        self.num_edit.textChanged.connect(self._on_numeric_ui_changed)
        self.num_edit.returnPressed.connect(self._apply)
        self.op_combo.currentIndexChanged.connect(self._on_numeric_ui_changed)

        top = QHBoxLayout()
        top.addWidget(self.btn_all)
        top.addWidget(self.btn_none)

        buttons = QHBoxLayout()
        buttons.addWidget(self.btn_clear)
        buttons.addStretch()
        buttons.addWidget(self.btn_ok)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        layout.addWidget(QLabel("Фильтр значений"))

        if numeric:
            num_row = QHBoxLayout()
            num_row.addWidget(self.op_combo, 1)
            num_row.addWidget(self.num_edit, 1)
            layout.addLayout(num_row)

        layout.addWidget(self.search)
        layout.addLayout(top)
        layout.addWidget(self.list, 1)
        layout.addLayout(buttons)

        self._initial_selected = selected
        self._rebuild()

    @staticmethod
    def _sort_key(value: str):
        try:
            return (0, float(value.replace(" ", "").replace(",", ".")))
        except ValueError:
            return (1, value.lower())

    def _current_numeric(self) -> tuple[str, float] | None:
        if not self._numeric_enabled:
            return None
        text = self.num_edit.text().strip().replace(" ", "").replace(",", ".")
        if not text:
            return None
        try:
            return self.op_combo.currentData(), float(text)
        except ValueError:
            return None

    def _passes_numeric(self, value: str) -> bool:
        numeric = self._current_numeric()
        if numeric is None:
            return True
        op, threshold = numeric
        try:
            num = float(str(value).replace(" ", "").replace(",", "."))
        except ValueError:
            return False
        return compare_numeric(num, op, threshold)

    def _on_numeric_ui_changed(self, *_args) -> None:
        self._rebuild()
        numeric = self._current_numeric()
        if numeric is not None:
            self.preview_changed.emit({"values": None, "numeric": numeric})
        elif self._initial_selected is not None:
            self.preview_changed.emit({"values": self._initial_selected, "numeric": None})
        else:
            self.preview_changed.emit(None)

    def _rebuild(self) -> None:
        needle = self.search.text().strip().lower()
        needle_digits = "".join(c for c in needle if c.isdigit())
        current_checked = self._checked_now()
        if self._initial_selected is not None and not current_checked and self.list.count() == 0:
            current_checked = set(self._initial_selected)

        self.list.clear()
        for value in self._all_values:
            if not self._passes_numeric(value):
                continue
            display = value if value != "" else "(пусто)"
            if needle:
                value_l = value.lower()
                display_l = display.lower()
                ok = needle in display_l or needle in value_l
                if self._date_search and needle_digits:
                    value_digits = "".join(c for c in value if c.isdigit())
                    ok = ok or value_digits.startswith(needle_digits) or needle_digits in value_digits
                if not ok:
                    continue
            item = QListWidgetItem()
            cb = QCheckBox(display)
            if self._initial_selected is None and not current_checked:
                cb.setChecked(True)
            elif current_checked:
                cb.setChecked(value in current_checked)
            elif self._initial_selected is not None:
                cb.setChecked(value in self._initial_selected)
            else:
                cb.setChecked(True)
            self.list.addItem(item)
            self.list.setItemWidget(item, cb)
            item.setData(Qt.ItemDataRole.UserRole, value)

    def _checked_now(self) -> set[str]:
        result = set()
        for i in range(self.list.count()):
            item = self.list.item(i)
            w = self.list.itemWidget(item)
            if isinstance(w, QCheckBox) and w.isChecked():
                result.add(item.data(Qt.ItemDataRole.UserRole))
        return result

    def _matching_values(self) -> list[str]:
        return [v for v in self._all_values if self._passes_numeric(v)]

    def _select_all(self) -> None:
        for i in range(self.list.count()):
            w = self.list.itemWidget(self.list.item(i))
            if isinstance(w, QCheckBox):
                w.setChecked(True)

    def _select_none(self) -> None:
        for i in range(self.list.count()):
            w = self.list.itemWidget(self.list.item(i))
            if isinstance(w, QCheckBox):
                w.setChecked(False)

    def _apply(self) -> None:
        checked = self._checked_now()
        numeric = self._current_numeric()
        matching = self._matching_values()
        search_on = bool(self.search.text().strip())
        if not search_on and matching and set(matching).issubset(checked):
            values = None
        elif not numeric and len(checked) >= len(self._all_values):
            values = None
        else:
            values = checked
        if values is None and numeric is None:
            self.applied.emit(None)
        else:
            self.applied.emit({"values": values, "numeric": numeric})

    def _clear(self) -> None:
        self.applied.emit(None)


def make_filter_menu(
    parent,
    values: list[str],
    selected: set[str] | None,
    on_apply,
    *,
    numeric: bool = False,
    numeric_filter: tuple[str, float] | None = None,
    date_search: bool = False,
    on_preview=None,
    previous_state=None,
) -> QMenu:
    menu = QMenu(parent)
    popup = ColumnFilterPopup(
        values,
        selected,
        numeric=numeric,
        numeric_filter=numeric_filter,
        date_search=date_search,
    )
    applied = {"done": False}

    def do_apply(sel):
        applied["done"] = True
        on_apply(sel)
        menu.close()

    popup.applied.connect(do_apply)
    if on_preview:
        popup.preview_changed.connect(on_preview)

    def on_hide():
        if not applied["done"] and on_preview is not None:
            on_apply(previous_state)

    menu.aboutToHide.connect(on_hide)
    action = QWidgetAction(menu)
    action.setDefaultWidget(popup)
    menu.addAction(action)
    return menu


class StatusBadgeDelegate(QStyledItemDelegate):
    """Оплачен / Не оплачен — прямоугольник со скруглёнными углами (rich-swatch)."""

    RED_BG = QColor("#ffebee")
    RED_FG = QColor("#b71c1c")
    RED_BD = QColor("#ef9a9a")
    GREEN_BG = QColor("#e8f5e9")
    GREEN_FG = QColor("#1b5e20")
    GREEN_BD = QColor("#a5d6a7")

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index) -> None:
        text = index.data(Qt.ItemDataRole.DisplayRole) or ""
        if text not in ("Оплачен", "Не оплачен"):
            return super().paint(painter, option, index)

        if option.state & QStyle.StateFlag.State_Selected:
            painter.fillRect(option.rect, option.palette.highlight())
        else:
            painter.fillRect(option.rect, option.backgroundBrush)

        if text == "Оплачен":
            bg, fg, bd = self.GREEN_BG, self.GREEN_FG, self.GREEN_BD
        else:
            bg, fg, bd = self.RED_BG, self.RED_FG, self.RED_BD

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        metrics = option.fontMetrics
        text_w = metrics.horizontalAdvance(text) + 16
        text_h = metrics.height() + 4
        x = option.rect.x() + max(4, (option.rect.width() - text_w) // 2)
        y = option.rect.y() + max(2, (option.rect.height() - text_h) // 2)
        badge = QRect(x, y, text_w, text_h)
        painter.setPen(QPen(bd, 1))
        painter.setBrush(bg)
        painter.drawRoundedRect(badge, 4, 4)
        painter.setPen(fg)
        font = QFont(option.font)
        font.setBold(True)
        painter.setFont(font)
        painter.drawText(badge, Qt.AlignmentFlag.AlignCenter, text)
        painter.restore()
