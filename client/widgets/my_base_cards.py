"""Card view for director «Моя база»: horizontal blocks instead of a table."""

from __future__ import annotations

from typing import Any, Optional

from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from shared.constants import ACCOUNTANT_COST_FIELD_LABELS, DECLARANT_COST_FIELD_LABELS


def _fmt_value(value: Any) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:,.2f}".replace(",", " ")
    text = str(value).strip()
    return text if text else "—"


def _fmt_money(value: Any) -> str:
    try:
        return f"{float(value or 0):,.2f}".replace(",", " ")
    except (TypeError, ValueError):
        return "0.00"


def _as_float(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0


DECLARANT_CARD_KEYS = (
    "dt_number",
    "dt_issue_date",
    "customer",
    "goods_count",
    "customs_control",
    "client_manager",
    "declarant_name",
    "note",
)

ACCOUNTANT_CARD_KEYS = (
    "contract_number",
    "contract_date",
    "invoice_number",
    "act_number",
    "main_sheet_price",
    "extra_goods_qty",
    "extra_goods_price",
    "total_rub",
    "payment_status",
    "accountant_note",
    "tax_dt",
)


class _FieldBlock(QFrame):
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        self.setObjectName("myBaseInnerBlock")
        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(12, 12, 12, 12)
        self._root.setSpacing(8)
        head = QLabel(title)
        head.setObjectName("myBaseBlockTitle")
        self._root.addWidget(head)
        self._fields = QVBoxLayout()
        self._fields.setContentsMargins(0, 0, 0, 0)
        self._fields.setSpacing(8)
        self._root.addLayout(self._fields)
        self._root.addStretch(1)
        self._values: dict[str, QLabel] = {}

    def set_fields(self, keys: tuple[str, ...], labels: dict[str, str], row: dict) -> None:
        while self._fields.count():
            item = self._fields.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._values.clear()
        for key in keys:
            label_key = "note" if key == "accountant_note" else key
            caption = labels.get(label_key, key)
            cell = QWidget()
            cell_lay = QVBoxLayout(cell)
            cell_lay.setContentsMargins(0, 0, 0, 0)
            cell_lay.setSpacing(2)
            cap = QLabel(caption)
            cap.setObjectName("myBaseFieldCaption")
            val = QLabel(_fmt_value(row.get(key)))
            val.setWordWrap(True)
            val.setObjectName("myBaseFieldValue")
            cell_lay.addWidget(cap)
            cell_lay.addWidget(val)
            self._fields.addWidget(cell)
            self._values[key] = val


class _FinanceMini(QFrame):
    """Director finance block: paid/unpaid rows; BKT is one shared editable field."""

    bkt_changed = Signal(float)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("myBaseInnerBlock")
        self._paid_data: dict = {}
        self._unpaid_data: dict = {}
        self._syncing = False

        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(4)
        title = QLabel("Директор")
        title.setObjectName("myBaseBlockTitle")
        lay.addWidget(title)

        self.paid = self._make_row(True)
        self.unpaid = self._make_row(False)
        lay.addWidget(self.paid)
        lay.addWidget(self.unpaid)
        lay.addStretch(1)

        self.paid_bkt.valueChanged.connect(lambda v: self._on_bkt_edited(self.paid_bkt, v))
        self.unpaid_bkt.valueChanged.connect(lambda v: self._on_bkt_edited(self.unpaid_bkt, v))

        self._save_timer = QTimer(self)
        self._save_timer.setSingleShot(True)
        self._save_timer.setInterval(400)
        self._save_timer.timeout.connect(self._emit_bkt)

    def _make_row(self, paid: bool) -> QFrame:
        frame = QFrame()
        frame.setObjectName("financeRowPaid" if paid else "financeRowUnpaid")
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(8, 6, 8, 6)
        fl.setSpacing(4)
        head = QLabel("Оплачено" if paid else "Не оплачено")
        head.setObjectName("statsCaption")
        fl.addWidget(head)
        labels: dict[str, QLabel] = {}
        bkt_spin: QDoubleSpinBox | None = None
        for key, caption in (
            ("dt", "ДТ"),
            ("services_out", "Услуги исх."),
            ("services_in", "Услуги вх."),
            ("tax_dt", "Налог за ДТ"),
            ("tax_services", "Налог за услуги"),
            ("bkt", "БКТ"),
            ("profit", "Прибыль"),
        ):
            cell = QWidget()
            cell_lay = QVBoxLayout(cell)
            cell_lay.setContentsMargins(0, 0, 0, 0)
            cell_lay.setSpacing(1)
            cap = QLabel(caption)
            cap.setObjectName("myBaseFieldCaption")
            cell_lay.addWidget(cap)
            if key == "bkt":
                spin = QDoubleSpinBox()
                spin.setDecimals(2)
                spin.setMaximum(10**12)
                spin.setMinimum(-10**12)
                spin.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
                spin.setObjectName("myBaseBktEdit")
                cell_lay.addWidget(spin)
                bkt_spin = spin
            else:
                val = QLabel("0.00")
                val.setObjectName("myBaseFieldValue")
                cell_lay.addWidget(val)
                labels[key] = val
            fl.addWidget(cell)
        frame._labels = labels  # type: ignore[attr-defined]
        if paid:
            self.paid_bkt = bkt_spin  # type: ignore[assignment]
        else:
            self.unpaid_bkt = bkt_spin  # type: ignore[assignment]
        return frame

    def set_slices(self, paid: Optional[dict], unpaid: Optional[dict], *, editable: bool = True) -> None:
        self._paid_data = dict(paid or {})
        self._unpaid_data = dict(unpaid or {})
        self._apply_readonly(self.paid, self._paid_data)
        self._apply_readonly(self.unpaid, self._unpaid_data)
        total = _as_float(self._paid_data.get("bkt")) + _as_float(self._unpaid_data.get("bkt"))
        self._syncing = True
        self.paid_bkt.setValue(total)
        self.unpaid_bkt.setValue(total)
        self._syncing = False
        self.paid_bkt.setEnabled(editable)
        self.unpaid_bkt.setEnabled(editable)
        self._recalc_profits(total)

    def _apply_readonly(self, frame: QFrame, data: dict) -> None:
        for key, lbl in frame._labels.items():  # type: ignore[attr-defined]
            if key == "profit":
                continue
            lbl.setText(_fmt_money(data.get(key)))

    def _on_bkt_edited(self, source: QDoubleSpinBox, value: float) -> None:
        if self._syncing:
            return
        self._syncing = True
        other = self.unpaid_bkt if source is self.paid_bkt else self.paid_bkt
        other.setValue(value)
        self._syncing = False
        self._recalc_profits(value)
        self._save_timer.start()

    def _split_bkt(self, total: float) -> tuple[float, float]:
        old_paid = _as_float(self._paid_data.get("bkt"))
        old_unpaid = _as_float(self._unpaid_data.get("bkt"))
        old_total = old_paid + old_unpaid
        if old_total > 1e-9:
            paid = total * (old_paid / old_total)
            return paid, total - paid
        return 0.0, total

    def _recalc_profits(self, bkt_total: float) -> None:
        bkt_paid, bkt_unpaid = self._split_bkt(bkt_total)
        for frame, data, bkt in (
            (self.paid, self._paid_data, bkt_paid),
            (self.unpaid, self._unpaid_data, bkt_unpaid),
        ):
            profit = (
                _as_float(data.get("dt"))
                + _as_float(data.get("services_out"))
                - _as_float(data.get("services_in"))
                - _as_float(data.get("tax_dt"))
                - _as_float(data.get("tax_services"))
                - bkt
            )
            frame._labels["profit"].setText(_fmt_money(profit))  # type: ignore[attr-defined]

    def _emit_bkt(self) -> None:
        self.bkt_changed.emit(float(self.paid_bkt.value()))

    def current_bkt(self) -> float:
        return float(self.paid_bkt.value())


class MyBaseCard(QFrame):
    """One aggregated row as a horizontal trio of blocks."""

    selected = Signal(object)
    double_clicked = Signal(object)
    bkt_changed = Signal(dict, float)  # row, bkt

    def __init__(self, row: dict, parent=None):
        super().__init__(parent)
        self.row = row
        self.setObjectName("myBaseCard")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        self.setMinimumWidth(720)
        self.setMaximumWidth(900)

        self.dec = _FieldBlock("Декларант")
        self.acc = _FieldBlock("Бухгалтер")
        self.fin = _FinanceMini()

        row_lay = QHBoxLayout(self)
        row_lay.setContentsMargins(10, 10, 10, 10)
        row_lay.setSpacing(10)
        row_lay.addWidget(self.dec, 1)
        row_lay.addWidget(self.acc, 1)
        row_lay.addWidget(self.fin, 1)

        self.dec.set_fields(DECLARANT_CARD_KEYS, DECLARANT_COST_FIELD_LABELS, row)
        self.acc.set_fields(ACCOUNTANT_CARD_KEYS, ACCOUNTANT_COST_FIELD_LABELS, row)
        editable = bool(row.get("accountant_id"))
        self.fin.set_slices(row.get("finance_paid"), row.get("finance_unpaid"), editable=editable)
        self.fin.bkt_changed.connect(self._on_bkt_changed)

    def _on_bkt_changed(self, value: float) -> None:
        self.bkt_changed.emit(self.row, value)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.selected.emit(self)
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.double_clicked.emit(self)
        super().mouseDoubleClickEvent(event)

    def set_selected(self, active: bool) -> None:
        self.setObjectName("myBaseCardSelected" if active else "myBaseCard")
        self.style().unpolish(self)
        self.style().polish(self)


class MyBaseCardsView(QWidget):
    """Horizontally scrollable cards + text filter (no column filters)."""

    filter_requested = Signal()
    row_double_clicked = Signal(dict)
    create_clicked = Signal()
    delete_requested = Signal(dict)
    visible_rows_changed = Signal(list)
    bkt_changed = Signal(dict, float)

    def __init__(self, parent=None, *, show_create: bool = True):
        super().__init__(parent)
        self.rows: list[dict] = []
        self._selected: Optional[MyBaseCard] = None
        self._cards: list[MyBaseCard] = []
        self._ctx_delete_enabled = False

        self.search = QLineEdit()
        self.search.setPlaceholderText("Текстовый фильтр...")
        self.create_btn = QPushButton("Создать")
        self.create_btn.setObjectName("primaryButton")
        self.create_btn.setVisible(show_create)
        self.create_btn.clicked.connect(self.create_clicked.emit)

        top = QHBoxLayout()
        top.addWidget(self.search, 1)
        top.addWidget(self.create_btn)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.host = QWidget()
        self.row_lay = QHBoxLayout(self.host)
        self.row_lay.setContentsMargins(4, 4, 4, 4)
        self.row_lay.setSpacing(12)
        self.row_lay.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.row_lay.addStretch(1)
        self.scroll.setWidget(self.host)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addLayout(top)
        lay.addWidget(self.scroll, 1)

        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(250)
        self._search_timer.timeout.connect(self.filter_requested.emit)
        self.search.textChanged.connect(lambda *_: self._search_timer.start())

        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self._on_context_menu)

    def set_context_delete_enabled(self, enabled: bool) -> None:
        self._ctx_delete_enabled = bool(enabled)

    def get_text_filter(self) -> str:
        return self.search.text().strip()

    def selected_row(self) -> Optional[dict]:
        return self._selected.row if self._selected else None

    def set_rows(self, rows: list[dict]) -> None:
        self.rows = rows or []
        while self.row_lay.count() > 1:
            item = self.row_lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()
        self._cards.clear()
        self._selected = None
        for row in self.rows:
            card = MyBaseCard(row)
            card.selected.connect(self._select_card)
            card.double_clicked.connect(lambda c: self.row_double_clicked.emit(c.row))
            card.bkt_changed.connect(self.bkt_changed.emit)
            self.row_lay.insertWidget(self.row_lay.count() - 1, card)
            self._cards.append(card)
        self.visible_rows_changed.emit(list(self.rows))

    def _select_card(self, card: MyBaseCard) -> None:
        self._selected = card
        for c in self._cards:
            c.set_selected(c is card)

    def _on_context_menu(self, pos) -> None:
        if not self._ctx_delete_enabled or not self._selected:
            return
        menu = QMenu(self)
        action = menu.addAction("Удалить запись")
        if menu.exec(self.mapToGlobal(pos)) == action:
            self.delete_requested.emit(self._selected.row)
