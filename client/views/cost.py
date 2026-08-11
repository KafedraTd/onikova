from __future__ import annotations

from typing import Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QDoubleSpinBox,
    QSplitter,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from client.api_client import ApiClient, ApiError
from client.widgets.data_table import DataTableWidget
from client.widgets.date_tree import DateTreeWidget
from client.widgets.detail_panel import DetailPanel
from client.widgets.director_finance_bar import DirectorFinanceBar
from client.widgets.bento_card import BentoCard
from client.widgets.my_base_cards import MyBaseCardsView
from client.widgets.section_view import SectionView
from client.widgets.stats_bar import StatsBar
from shared.constants import (
    DECLARANT_COST_FIELD_LABELS,
    PAYMENT_STATUSES,
    Role,
    Section,
)


DECLARANT_FIELDS = [
    {"key": "dt_number", "label": "Номер ДТ", "type": "str"},
    {"key": "dt_issue_date", "label": "Дата выпуска ДТ", "type": "date"},
    {
        "key": "customer",
        "label": "Заказчик",
        "type": "lookup",
        "source": "counterparties",
        "display_key": "name",
        "id_key": "id",
        "id_field": "customer_id",
        "fill": {},
    },
    {"key": "goods_count", "label": "Товаров в ДТ", "type": "int"},
    {"key": "customs_control", "label": "ТК", "type": "combo", "options": ["", "Досмотр", "Осмотр", "ИДК", "Экспертиза"]},
    {"key": "client_manager", "label": "Менеджер клиента", "type": "str"},
    {"key": "declarant_name", "label": "Декларант", "type": "str"},
    {"key": "note", "label": "Примечание", "type": "text"},
]


def declarant_fields_for_user(user: dict) -> list[dict]:
    fields = [dict(f) for f in DECLARANT_FIELDS]
    for f in fields:
        if f["key"] == "customs_control":
            f["options"] = ["", "Досмотр", "Осмотр", "ИДК", "Экспертиза"]
        if f["key"] == "declarant_name" and user.get("role") == Role.DIRECTOR.value:
            f.update(
                {
                    "type": "lookup",
                    "source": "users",
                    "display_key": "full_name",
                    "id_key": "id",
                    "id_field": "declarant_user_id",
                    "fill": {},
                    "placeholder": "Выберите пользователя (ФИО)…",
                    "label_fn": lambda r: (
                        f"{r.get('full_name') or ''} ({r.get('role') or ''})".strip()
                    ),
                }
            )
    return fields


def _no_spin_buttons(widget: QSpinBox | QDoubleSpinBox) -> None:
    widget.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)


def _style_payment_combo(combo: QComboBox) -> None:
    paid = combo.currentText() == "Оплачен"
    combo.setObjectName("paymentStatusPaid" if paid else "paymentStatusUnpaid")
    combo.style().unpolish(combo)
    combo.style().polish(combo)
    combo.update()


def _make_payment_combo(initial: str = "Не оплачен") -> QComboBox:
    combo = QComboBox()
    combo.addItems(list(PAYMENT_STATUSES))
    if initial in PAYMENT_STATUSES:
        combo.setCurrentText(initial)
    else:
        combo.setCurrentText("Не оплачен")
    combo.currentTextChanged.connect(lambda _t: _style_payment_combo(combo))
    _style_payment_combo(combo)
    return combo


class CollapsibleNoteEdit(QTextEdit):
    """Свернутое примечание: высота ≈ подписи; клик раскрывает для ввода."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._expanded = False
        fm = self.fontMetrics()
        # Высота ≈ строка подписи + padding из QSS, без вертикального скролла
        self._collapsed_h = max(24, fm.height() + 12)
        self._expanded_h = 56
        self.setTabChangesFocus(True)
        self.setAcceptRichText(False)
        self._apply_collapsed()

    def _apply_collapsed(self) -> None:
        self._expanded = False
        self.setFixedHeight(self._collapsed_h)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.viewport().setCursor(Qt.CursorShape.PointingHandCursor)
        # Одна видимая строка без скролла
        self.setLineWrapMode(QTextEdit.LineWrapMode.NoWrap)

    def _apply_expanded(self) -> None:
        self._expanded = True
        self.setFixedHeight(self._expanded_h)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.setCursor(Qt.CursorShape.IBeamCursor)
        self.viewport().setCursor(Qt.CursorShape.IBeamCursor)
        self.setLineWrapMode(QTextEdit.LineWrapMode.WidgetWidth)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if not self._expanded:
            self._apply_expanded()
            self.setFocus(Qt.FocusReason.MouseFocusReason)
        super().mousePressEvent(event)

    def focusOutEvent(self, event) -> None:
        super().focusOutEvent(event)
        if self._expanded:
            self._apply_collapsed()


class RebillServiceBlock(QFrame):
    """Один блок услуги в перевыставлении (аналог строки таблицы)."""

    selected = Signal(object)  # self

    def __init__(self, service_names: list[str], data: Optional[dict] = None, parent=None):
        super().__init__(parent)
        self.setObjectName("rebillBlock")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        data = data or {}

        self.service = QComboBox()
        self.service.setEditable(False)
        self._fill_service_combo(service_names, data.get("service_name") or "")

        self.incoming_invoice = QLineEdit(str(data.get("incoming_invoice") or ""))
        self.incoming_amount = QDoubleSpinBox()
        self.incoming_amount.setDecimals(2)
        self.incoming_amount.setMaximum(10**12)
        _no_spin_buttons(self.incoming_amount)
        try:
            self.incoming_amount.setValue(float(data.get("incoming_amount") or 0))
        except (TypeError, ValueError):
            self.incoming_amount.setValue(0)

        self.outgoing_invoice = QLineEdit(str(data.get("outgoing_invoice") or ""))
        self.outgoing_amount = QDoubleSpinBox()
        self.outgoing_amount.setDecimals(2)
        self.outgoing_amount.setMaximum(10**12)
        _no_spin_buttons(self.outgoing_amount)
        # По умолчанию исходящая = входящая; при загрузке — сохранённое значение
        if "outgoing_amount" in data and data.get("outgoing_amount") is not None:
            try:
                self.outgoing_amount.setValue(float(data.get("outgoing_amount") or 0))
            except (TypeError, ValueError):
                self.outgoing_amount.setValue(self.incoming_amount.value())
        else:
            self.outgoing_amount.setValue(self.incoming_amount.value())

        self.payment_status = _make_payment_combo(data.get("payment_status") or "Не оплачен")
        self.note = CollapsibleNoteEdit()
        self.note.setPlainText(str(data.get("note") or ""))

        self.tax_service = QDoubleSpinBox()
        self.tax_service.setDecimals(2)
        self.tax_service.setMaximum(10**12)
        _no_spin_buttons(self.tax_service)
        self.tax_service.setReadOnly(True)
        self.outgoing_amount.valueChanged.connect(self._recalc_tax)
        self.incoming_amount.valueChanged.connect(self._mirror_outgoing_from_incoming)
        self._recalc_tax()

        form = QFormLayout(self)
        form.setContentsMargins(12, 12, 12, 12)
        form.setSpacing(8)
        form.addRow("Услуга:", self.service)
        form.addRow("Вх.счет:", self.incoming_invoice)
        form.addRow("Σ вх.счета:", self.incoming_amount)
        form.addRow("Ис.счет:", self.outgoing_invoice)
        form.addRow("Σ ис.счета:", self.outgoing_amount)
        form.addRow("Статус:", self.payment_status)
        form.addRow("Примечание:", self.note)
        form.addRow("Налог:", self.tax_service)

    def _recalc_tax(self, *_args) -> None:
        self.tax_service.setValue(round(float(self.outgoing_amount.value()) * 0.08, 2))

    def _mirror_outgoing_from_incoming(self, value: float) -> None:
        # Односторонняя связь: входящая → исходящая; обратной нет
        self.outgoing_amount.blockSignals(True)
        self.outgoing_amount.setValue(value)
        self.outgoing_amount.blockSignals(False)
        self._recalc_tax()

    def _fill_service_combo(self, names: list[str], current: str = "") -> None:
        self.service.blockSignals(True)
        self.service.clear()
        self.service.addItem("")
        for name in names:
            self.service.addItem(name)
        cur = (current or "").strip()
        if cur:
            idx = self.service.findText(cur)
            if idx < 0:
                # Сохранённое значение вне справочника — показываем, без ручного ввода
                self.service.addItem(cur)
                idx = self.service.findText(cur)
            self.service.setCurrentIndex(max(0, idx))
        else:
            self.service.setCurrentIndex(0)
        self.service.blockSignals(False)

    def mousePressEvent(self, event) -> None:
        self.selected.emit(self)
        super().mousePressEvent(event)

    def set_selected(self, active: bool) -> None:
        self.setObjectName("rebillBlockSelected" if active else "rebillBlock")
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def set_service_names(self, names: list[str]) -> None:
        self._fill_service_combo(names, self.service.currentText())

    def to_dict(self) -> dict:
        return {
            "service_name": self.service.currentText().strip(),
            "incoming_invoice": self.incoming_invoice.text().strip(),
            "incoming_amount": str(self.incoming_amount.value()),
            "outgoing_invoice": self.outgoing_invoice.text().strip(),
            "outgoing_amount": str(self.outgoing_amount.value()),
            "payment_status": self.payment_status.currentText() or "Не оплачен",
            "note": self.note.toPlainText(),
            "tax_service": str(self.tax_service.value()),
        }


COST_DATE_KEYS = ("dt_issue_date", "created_at", "updated_at")

COST_COLUMN_TOOLTIPS = {
    "dt_issue_date": "Дата выпуска ДТ",
    "created_at": "Дата создания",
    "updated_at": "Дата посл. изм.",
    "goods_count": "Товаров в ДТ",
}


def cost_table_columns(keys_labels: list[tuple[str, str]]) -> list[dict]:
    short = {
        "dt_issue_date": "Дата вып.",
        "created_at": "Дата созд.",
        "updated_at": "Дата изм.",
        "goods_count": "Тов.",
        "total_rub": "Итого",
        "customs_control": "ТК",
    }
    cols = []
    for key, full_label in keys_labels:
        label = short.get(key, full_label)
        if key == "total_rub":
            label = "Итого"
        tip = COST_COLUMN_TOOLTIPS.get(key, full_label if label != full_label else "")
        if key == "total_rub" and full_label != "Итого":
            tip = full_label
        if key == "customs_control":
            tip = "Таможенный контроль"
        stretch_keys = ("customer", "declarant_name", "client_manager")
        align = "left"
        if key == "goods_count":
            align = "center"
        elif key == "total_rub":
            align = "right"
        elif key in ("bkt", "profit"):
            align = "right"
        cols.append(
            {
                "key": key,
                "label": label,
                "tooltip": tip,
                "date_only": key in COST_DATE_KEYS,
                "equal_group": "cost_dates" if key in COST_DATE_KEYS else None,
                "fit_content": key not in (*stretch_keys, "total_rub", "bkt", "profit"),
                "stretch": key in stretch_keys,
                "width_ratio_to_group": ("cost_dates", 1.25) if key == "total_rub" else None,
                "badge_status": key == "payment_status",
                "numeric": key in ("goods_count", "total_rub", "bkt", "profit"),
                "align": align,
            }
        )
    return cols


AGGREGATED_COST_COLUMNS = cost_table_columns(
    [
        ("dt_number", "Номер ДТ"),
        ("dt_issue_date", "Дата выпуска ДТ"),
        ("customer", "Заказчик"),
        ("goods_count", "Товаров в ДТ"),
        ("client_manager", "Менеджер клиента"),
        ("declarant_name", "Декларант"),
        ("invoice_number", "Номер счета"),
        ("total_rub", "Итого, руб"),
        ("payment_status", "Статус"),
        ("created_at", "Дата создания"),
        ("updated_at", "Дата посл. изм."),
    ]
)

DIRECTOR_AGGREGATED_COLUMNS = cost_table_columns(
    [
        ("dt_number", "Номер ДТ"),
        ("dt_issue_date", "Дата выпуска ДТ"),
        ("customer", "Заказчик"),
        ("goods_count", "Товаров в ДТ"),
        ("client_manager", "Менеджер клиента"),
        ("declarant_name", "Декларант"),
        ("invoice_number", "Номер счета"),
        ("total_rub", "Итого, руб"),
        ("bkt", "БКТ"),
        ("profit", "Прибыль"),
        ("payment_status", "Статус"),
        ("created_at", "Дата создания"),
        ("updated_at", "Дата посл. изм."),
    ]
)

DECLARANT_TABLE_COLUMNS = cost_table_columns(
    [(k, DECLARANT_COST_FIELD_LABELS[k]) for k in DECLARANT_COST_FIELD_LABELS]
)


class AccountantForm(QWidget):
    def __init__(self, api: ApiClient, parent=None, *, show_director_finance: bool = False):
        super().__init__(parent)
        self.api = api
        self.show_director_finance = show_director_finance
        self.declarant_id: Optional[int] = None
        self.accountant_id: Optional[int] = None
        self.customer_id: Optional[int] = None
        self.contract_id: Optional[int] = None
        self._contracts: list[dict] = []
        self._contract_number = ""
        self._contract_date = ""
        self._goods_count = 0
        self._calc_suppress = False
        self._hdr_labels: dict[str, QLabel] = {}
        self.finance_bar: Optional[DirectorFinanceBar] = None

        contract_box = QGroupBox("Договоры")
        contract_outer = QVBoxLayout(contract_box)
        contract_outer.setContentsMargins(8, 14, 8, 8)
        contract_outer.setSpacing(8)

        row1 = self._make_primary_header_row()
        row2 = self._make_info_row(
            (
                ("dt", "Номер ДТ"),
                ("goods", "Товаров"),
                ("customs", "ТК"),
                ("declarant", "Декларант"),
            ),
            primary=False,
        )
        self.declarant_note = QLabel("")
        self.declarant_note.setObjectName("declarantNoteBanner")
        self.declarant_note.setWordWrap(True)
        self.declarant_note.hide()

        contract_outer.addWidget(row1)
        contract_outer.addWidget(row2)
        contract_outer.addWidget(self.declarant_note)

        self.invoice_number = QLineEdit()
        self.act_number = QLineEdit()
        self.main_sheet_price = QSpinBox()
        self.main_sheet_price.setMaximum(10**9)
        self.extra_goods_qty = QSpinBox()
        self.extra_goods_qty.setMaximum(10**9)
        self.extra_goods_price = QSpinBox()
        self.extra_goods_price.setMaximum(10**9)
        self.total_rub = QSpinBox()
        self.total_rub.setMaximum(10**9)
        self.payment_status = _make_payment_combo()
        self.note = QTextEdit()
        self.note.setMaximumHeight(60)
        self.tax_dt = QDoubleSpinBox()
        self.tax_dt.setDecimals(2)
        self.tax_dt.setMaximum(10**12)

        for spin in (
            self.main_sheet_price,
            self.extra_goods_qty,
            self.extra_goods_price,
            self.total_rub,
            self.tax_dt,
        ):
            _no_spin_buttons(spin)

        for spin in (self.main_sheet_price, self.extra_goods_qty, self.extra_goods_price):
            spin.valueChanged.connect(self._recalc_totals)
        self.total_rub.valueChanged.connect(lambda *_: self._refresh_finance_bar())
        self.tax_dt.valueChanged.connect(lambda *_: self._refresh_finance_bar())
        self.payment_status.currentTextChanged.connect(lambda *_: self._refresh_finance_bar())

        invoice_box = QGroupBox("Счет за ДТ")
        inf = QFormLayout(invoice_box)
        inf.addRow("Номер счета:", self.invoice_number)
        inf.addRow("Номер акта:", self.act_number)
        inf.addRow("Осн.лист - Цена, руб:", self.main_sheet_price)
        inf.addRow("Доп.товар - Кол-во:", self.extra_goods_qty)
        inf.addRow("Доп.товар - Цена, руб:", self.extra_goods_price)
        inf.addRow("Итого, руб:", self.total_rub)
        inf.addRow("Статус:", self.payment_status)
        inf.addRow("Примечание:", self.note)
        inf.addRow("Налог за ДТ:", self.tax_dt)

        self._service_names: list[str] = []
        self._rebill_blocks: list[RebillServiceBlock] = []
        self._selected_rebill: Optional[RebillServiceBlock] = None

        rebill_box = QGroupBox("Перевыставление счета")
        rb_layout = QVBoxLayout(rebill_box)
        rb_btns = QHBoxLayout()
        self.btn_add_line = QPushButton("Добавить услугу")
        self.btn_del_line = QPushButton("Удалить услугу")
        self.btn_del_line.setObjectName("dangerButton")
        self.btn_add_line.clicked.connect(lambda: self._add_line())
        self.btn_del_line.clicked.connect(self._del_line)
        rb_btns.addWidget(self.btn_add_line)
        rb_btns.addWidget(self.btn_del_line)
        rb_btns.addStretch()
        rb_layout.addLayout(rb_btns)

        self.rebill_scroll = QScrollArea()
        self.rebill_scroll.setWidgetResizable(True)
        self.rebill_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.rebill_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.rebill_host = QWidget()
        self.rebill_row = QHBoxLayout(self.rebill_host)
        self.rebill_row.setContentsMargins(4, 4, 4, 4)
        self.rebill_row.setSpacing(10)
        self.rebill_row.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.rebill_row.addStretch(1)
        self.rebill_scroll.setWidget(self.rebill_host)
        rb_layout.addWidget(self.rebill_scroll, 1)

        bottom_row = QHBoxLayout()
        bottom_row.addWidget(invoice_box, 1)
        bottom_row.addWidget(rebill_box, 2)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(contract_box)
        layout.addLayout(bottom_row, 1)
        if show_director_finance:
            self.finance_bar = DirectorFinanceBar()
            self.finance_bar.changed.connect(self._refresh_finance_bar)
            layout.addWidget(self.finance_bar)

        self._reload_service_names()
        self._refresh_finance_bar()

    def _make_primary_header_row(self) -> QFrame:
        frame = QFrame()
        frame.setObjectName("statsFrame")
        row = QHBoxLayout(frame)
        row.setContentsMargins(18, 12, 18, 12)
        row.setSpacing(0)

        def add_sep() -> None:
            sep = QFrame()
            sep.setObjectName("statsSep")
            sep.setFrameShape(QFrame.Shape.VLine)
            sep.setFixedWidth(1)
            sep.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
            row.addWidget(sep)

        def add_pair(key: str, title: str) -> None:
            block = QWidget()
            bl = QHBoxLayout(block)
            bl.setContentsMargins(14, 0, 14, 0)
            bl.setSpacing(8)
            caption = QLabel(title)
            caption.setObjectName("statsCaption")
            value = QLabel("—")
            value.setObjectName("statsValue")
            value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            bl.addWidget(caption)
            bl.addWidget(value)
            self._hdr_labels[key] = value
            row.addWidget(block)

        add_pair("customer", "Заказчик")
        add_sep()
        add_pair("inn", "ИНН")
        add_sep()
        add_pair("kpp", "КПП")
        add_sep()

        # Одна подпись «Договор», затем номер и дата без разделителей между ними
        contract_block = QWidget()
        cbl = QHBoxLayout(contract_block)
        cbl.setContentsMargins(14, 0, 14, 0)
        cbl.setSpacing(10)
        cap = QLabel("Договор")
        cap.setObjectName("statsCaption")
        num = QLabel("—")
        num.setObjectName("statsValue")
        dt = QLabel("—")
        dt.setObjectName("statsValue")
        num.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        dt.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        cbl.addWidget(cap)
        cbl.addWidget(num)
        cbl.addWidget(dt)
        self._hdr_labels["contract_number"] = num
        self._hdr_labels["contract_date"] = dt
        row.addWidget(contract_block)

        row.addStretch(1)
        return frame

    def _make_info_row(self, items: tuple[tuple[str, str], ...], *, primary: bool) -> QFrame:
        frame = QFrame()
        frame.setObjectName("statsFrame" if primary else "statsFrameSecondary")
        row = QHBoxLayout(frame)
        row.setContentsMargins(18, 12 if primary else 10, 18, 12 if primary else 10)
        row.setSpacing(0)
        cap_name = "statsCaption" if primary else "statsCaptionSecondary"
        val_name = "statsValue" if primary else "statsValueSecondary"
        sep_name = "statsSep" if primary else "statsSepSecondary"
        for i, (key, title) in enumerate(items):
            if i:
                sep = QFrame()
                sep.setObjectName(sep_name)
                sep.setFrameShape(QFrame.Shape.VLine)
                sep.setFixedWidth(1)
                sep.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
                row.addWidget(sep)
            block = QWidget()
            bl = QHBoxLayout(block)
            bl.setContentsMargins(14, 0, 14, 0)
            bl.setSpacing(8)
            caption = QLabel(title)
            caption.setObjectName(cap_name)
            value = QLabel("—")
            value.setObjectName(val_name)
            value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            bl.addWidget(caption)
            bl.addWidget(value)
            self._hdr_labels[key] = value
            row.addWidget(block)
        row.addStretch(1)
        return frame

    def _set_hdr(self, key: str, text: str) -> None:
        label = self._hdr_labels.get(key)
        if label is None:
            return
        label.setText(text if text not in (None, "") else "—")

    def _set_declarant_note(self, note: str) -> None:
        text = (note or "").strip()
        if text:
            self.declarant_note.setText(f"Примечание: {text}")
            self.declarant_note.show()
        else:
            self.declarant_note.clear()
            self.declarant_note.hide()

    def set_header(
        self,
        customer: str,
        dt_number: str,
        goods: int,
        declarant_id: int,
        customer_id: Optional[int] = None,
        *,
        customs_control: str = "",
        declarant_name: str = "",
        note: str = "",
    ) -> None:
        self.declarant_id = declarant_id
        self.customer_id = customer_id
        self._goods_count = int(goods or 0)
        self._set_hdr("customer", customer or "")
        self._set_hdr("dt", dt_number or "")
        self._set_hdr("goods", str(self._goods_count))
        self._set_hdr("customs", customs_control or "")
        self._set_hdr("declarant", declarant_name or "")
        self._set_declarant_note(note)
        self._autoload_counterparty_and_contracts(customer, customer_id)

    def _recalc_totals(self, *_args) -> None:
        if self._calc_suppress:
            return
        total = int(self.main_sheet_price.value()) + int(self.extra_goods_qty.value()) * int(
            self.extra_goods_price.value()
        )
        self._calc_suppress = True
        self.total_rub.setValue(total)
        self.tax_dt.setValue(round(total * 0.08, 2))
        self._calc_suppress = False
        self._refresh_finance_bar()

    def _refresh_finance_bar(self) -> None:
        if self.finance_bar is None:
            return
        paid_status = "Оплачен"
        invoice_paid = self.payment_status.currentText() == paid_status
        dt_total = float(self.total_rub.value())
        tax_dt_total = float(self.tax_dt.value())
        out_paid = inn_paid = tax_svc_paid = 0.0
        out_unpaid = inn_unpaid = tax_svc_unpaid = 0.0
        for block in self._rebill_blocks:
            data = block.to_dict()
            out_v = float(data.get("outgoing_amount") or 0)
            inn_v = float(data.get("incoming_amount") or 0)
            tax_v = float(data.get("tax_service") or 0)
            if data.get("payment_status") == paid_status:
                out_paid += out_v
                inn_paid += inn_v
                tax_svc_paid += tax_v
            else:
                out_unpaid += out_v
                inn_unpaid += inn_v
                tax_svc_unpaid += tax_v
        self.finance_bar.update_slice(
            paid=True,
            dt=dt_total if invoice_paid else 0.0,
            services_out=out_paid,
            services_in=inn_paid,
            tax_dt=tax_dt_total if invoice_paid else 0.0,
            tax_services=tax_svc_paid,
        )
        self.finance_bar.update_slice(
            paid=False,
            dt=dt_total if not invoice_paid else 0.0,
            services_out=out_unpaid,
            services_in=inn_unpaid,
            tax_dt=tax_dt_total if not invoice_paid else 0.0,
            tax_services=tax_svc_unpaid,
        )

    def _refresh_auto_amounts(self, *, from_contract: Optional[dict] = None) -> None:
        qty = max(0, int(self._goods_count or 0) - 1)
        self._calc_suppress = True
        if from_contract is not None:
            self.main_sheet_price.setValue(int(from_contract.get("rate_dt") or 0))
            self.extra_goods_price.setValue(int(from_contract.get("rate_extra") or 0))
        self.extra_goods_qty.setValue(qty)
        self._calc_suppress = False
        self._recalc_totals()

    def _autoload_counterparty_and_contracts(self, customer_name: str, customer_id: Optional[int]) -> None:
        self._set_hdr("inn", "")
        self._set_hdr("kpp", "")
        try:
            options = self.api.get("/api/dictionaries/counterparties/options") or []
        except ApiError:
            options = []
        match = None
        if customer_id is not None:
            match = next((x for x in options if x.get("id") == customer_id), None)
        if match is None and customer_name:
            match = next((x for x in options if (x.get("name") or "") == customer_name), None)
        if match:
            self.customer_id = match.get("id")
            self._set_hdr("inn", match.get("inn") or "")
            self._set_hdr("kpp", match.get("kpp") or "")
        try:
            params = {}
            if self.customer_id is not None:
                params["customer_id"] = self.customer_id
            elif customer_name:
                params["customer_name"] = customer_name
            contracts = self.api.get("/api/dictionaries/contracts/by-customer", params=params) or []
        except ApiError:
            contracts = []
        self._set_contracts(contracts)

    def _format_contract_date(self, dt) -> str:
        if not dt:
            return ""
        if isinstance(dt, str) and "T" in dt:
            dt = dt[:10]
        if isinstance(dt, str) and len(dt) == 10 and "-" in dt:
            y, m, d = dt.split("-", 2)
            return f"{d}.{m}.{y}"
        return str(dt)

    def _apply_contract(self, contract: dict, *, apply_rates: bool = True) -> None:
        self.contract_id = int(contract["id"]) if contract.get("id") is not None else None
        num = contract.get("contract_number") or ""
        dt = self._format_contract_date(contract.get("contract_date"))
        self._contract_number = num
        self._contract_date = dt
        self._set_hdr("contract_number", num)
        self._set_hdr("contract_date", dt)
        if apply_rates:
            self._refresh_auto_amounts(from_contract=contract)

    def _set_contracts(self, contracts: list[dict], preferred_id: Optional[int] = None) -> None:
        self._contracts = contracts
        if preferred_id is not None:
            match = next((c for c in contracts if c.get("id") == preferred_id), None)
            if match:
                self._apply_contract(match, apply_rates=True)
                return
        if contracts:
            self._apply_contract(contracts[0], apply_rates=True)
            return
        self.contract_id = None
        self._contract_number = ""
        self._contract_date = ""
        self._set_hdr("contract_number", "")
        self._set_hdr("contract_date", "")
        self._refresh_auto_amounts(from_contract={"rate_dt": 0, "rate_extra": 0})

    def _select_contract_id(self, contract_id: Optional[int], *, apply_rates: bool = False) -> None:
        if contract_id is None:
            return
        match = next((c for c in self._contracts if c.get("id") == int(contract_id)), None)
        if match:
            self._apply_contract(match, apply_rates=apply_rates)

    def load_accountant(self, data: Optional[dict]) -> None:
        if not data:
            self.accountant_id = None
            # Суммы уже из договора в set_header — не обнуляем
            self.invoice_number.clear()
            self.act_number.clear()
            self.payment_status.setCurrentText("Не оплачен")
            _style_payment_combo(self.payment_status)
            self.note.clear()
            self._clear_rebill_blocks()
            if self.finance_bar is not None:
                self.finance_bar.set_bkt(0, 0)
            self._refresh_finance_bar()
            return
        self.accountant_id = data.get("id")
        if data.get("customer_id") is not None:
            self.customer_id = data.get("customer_id")
        preferred = data.get("contract_id")
        if preferred is not None:
            self._select_contract_id(preferred, apply_rates=False)
            if self.contract_id != int(preferred):
                if data.get("contract_number"):
                    self.contract_id = int(preferred)
                    self._contract_number = data.get("contract_number") or ""
                    self._contract_date = self._format_contract_date(data.get("contract_date"))
                    self._set_hdr("contract_number", self._contract_number)
                    self._set_hdr("contract_date", self._contract_date)
        elif data.get("contract_number"):
            self._contract_number = data.get("contract_number") or ""
            self._contract_date = self._format_contract_date(data.get("contract_date"))
            self._set_hdr("contract_number", self._contract_number)
            self._set_hdr("contract_date", self._contract_date)
        self.invoice_number.setText(data.get("invoice_number") or "")
        self.act_number.setText(data.get("act_number") or "")
        self._calc_suppress = True
        self.main_sheet_price.setValue(int(data.get("main_sheet_price") or 0))
        self.extra_goods_qty.setValue(int(data.get("extra_goods_qty") or 0))
        self.extra_goods_price.setValue(int(data.get("extra_goods_price") or 0))
        self.total_rub.setValue(int(data.get("total_rub") or 0))
        self.tax_dt.setValue(float(data.get("tax_dt") or 0))
        self._calc_suppress = False
        self.payment_status.setCurrentText(data.get("payment_status") or "Не оплачен")
        _style_payment_combo(self.payment_status)
        self.note.setPlainText(data.get("note") or "")
        if self.finance_bar is not None:
            self.finance_bar.set_bkt(
                float(data.get("bkt_paid") or 0),
                float(data.get("bkt_unpaid") or 0),
            )
        self._clear_rebill_blocks()
        for line in data.get("rebill_lines") or []:
            self._add_line(line)
        self._refresh_finance_bar()

    def _reload_service_names(self) -> None:
        rows: list = []
        try:
            rows = self.api.get("/api/dictionaries/services/options") or []
        except ApiError:
            try:
                rows = self.api.get("/api/dictionaries/services") or []
            except ApiError:
                rows = []
        names: set[str] = set()
        for item in rows:
            if isinstance(item, str):
                n = item.strip()
            elif isinstance(item, dict):
                n = (item.get("name") or "").strip()
            else:
                n = ""
            if n:
                names.add(n)
        self._service_names = sorted(names, key=str.casefold)
        for block in self._rebill_blocks:
            block.set_service_names(self._service_names)

    def _clear_rebill_blocks(self) -> None:
        for block in list(self._rebill_blocks):
            self.rebill_row.removeWidget(block)
            block.deleteLater()
        self._rebill_blocks.clear()
        self._selected_rebill = None

    def _select_rebill_block(self, block: RebillServiceBlock) -> None:
        self._selected_rebill = block
        for b in self._rebill_blocks:
            b.set_selected(b is block)

    def _add_line(self, line: Optional[dict] = None) -> None:
        if not isinstance(line, dict):
            line = {}
        block = RebillServiceBlock(self._service_names, line)
        block.selected.connect(self._select_rebill_block)
        block.incoming_amount.valueChanged.connect(lambda *_: self._refresh_finance_bar())
        block.outgoing_amount.valueChanged.connect(lambda *_: self._refresh_finance_bar())
        block.payment_status.currentTextChanged.connect(lambda *_: self._refresh_finance_bar())
        # Вставляем перед stretch справа
        self.rebill_row.insertWidget(self.rebill_row.count() - 1, block)
        self._rebill_blocks.append(block)
        self._select_rebill_block(block)
        self.rebill_scroll.ensureWidgetVisible(block)
        self._refresh_finance_bar()

    def _del_line(self) -> None:
        block = self._selected_rebill
        if block is None and self._rebill_blocks:
            block = self._rebill_blocks[-1]
        if block is None:
            return
        if block in self._rebill_blocks:
            self._rebill_blocks.remove(block)
        self.rebill_row.removeWidget(block)
        block.deleteLater()
        self._selected_rebill = None
        if self._rebill_blocks:
            self._select_rebill_block(self._rebill_blocks[-1])
        self._refresh_finance_bar()

    def collect(self) -> dict:
        lines = [block.to_dict() for block in self._rebill_blocks]
        date_text = self._contract_date.strip()
        if date_text and "." in date_text:
            parts = date_text.split(".")
            if len(parts) == 3:
                date_text = f"{parts[2]}-{parts[1]}-{parts[0]}"
        return {
            "declarant_record_id": self.declarant_id,
            "customer_id": self.customer_id,
            "contract_id": self.contract_id,
            "contract_number": self._contract_number.strip(),
            "contract_date": date_text or None,
            "invoice_number": self.invoice_number.text(),
            "act_number": self.act_number.text(),
            "main_sheet_price": self.main_sheet_price.value(),
            "extra_goods_qty": self.extra_goods_qty.value(),
            "extra_goods_price": self.extra_goods_price.value(),
            "total_rub": self.total_rub.value(),
            "payment_status": self.payment_status.currentText(),
            "note": self.note.toPlainText(),
            "tax_dt": self.tax_dt.value(),
            "bkt_paid": self.finance_bar.bkt_paid() if self.finance_bar else 0,
            "bkt_unpaid": self.finance_bar.bkt_unpaid() if self.finance_bar else 0,
            "rebill_lines": lines,
        }


class AccountantFormDialog(QDialog):
    def __init__(self, api: ApiClient, parent=None, *, show_director_finance: bool = False):
        super().__init__(parent)
        self.api = api
        self.setWindowTitle("Запись расчёта стоимости")
        self.resize(1100, 720)
        self.form = AccountantForm(api, show_director_finance=show_director_finance)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("Сохранить")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("Отмена")
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.form, 1)
        layout.addWidget(buttons)

    def open_for_row(self, row: dict) -> bool:
        self.form._reload_service_names()
        self.form.set_header(
            row.get("customer", ""),
            row.get("dt_number", ""),
            int(row.get("goods_count") or 0),
            row["declarant_id"],
            customer_id=row.get("customer_id"),
            customs_control=row.get("customs_control") or "",
            declarant_name=row.get("declarant_name") or "",
            note=row.get("note") or "",
        )
        try:
            acc = self.api.get(f"/api/cost/accountant/by-declarant/{row['declarant_id']}")
            self.form.load_accountant(acc)
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)
            return False
        return self.exec() == QDialog.DialogCode.Accepted

    def _save(self) -> None:
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            "Сохранить изменения?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        data = self.form.collect()
        try:
            if self.form.accountant_id:
                payload = {k: v for k, v in data.items() if k != "declarant_record_id"}
                self.api.put(f"/api/cost/accountant/{self.form.accountant_id}", json_body=payload)
            else:
                created = self.api.post("/api/cost/accountant", json_body=data)
                self.form.load_accountant(created)
            self.accept()
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)


def _update_cost_stats(stats: StatsBar, rows: list[dict]) -> None:
    customers = {str(r.get("customer") or "").strip() for r in rows if str(r.get("customer") or "").strip()}
    goods = sum(int(r.get("goods_count") or 0) for r in rows)
    invoices = sum(1 for r in rows if str(r.get("invoice_number") or "").strip())
    total = sum(int(r.get("total_rub") or 0) for r in rows)
    stats.update_stats(
        rows=len(rows),
        customers=len(customers),
        goods=goods,
        invoices=invoices,
        total=total,
    )


class CostView(QWidget):
    def __init__(self, api: ApiClient, user: dict, perms: dict, parent=None):
        super().__init__(parent)
        self.api = api
        self.user = user
        self.perms = perms
        self.role = user.get("role")

        if self.role == Role.DIRECTOR.value:
            self.tabs = QTabWidget()
            self.my_tab = self._build_aggregated("Моя база")
            self.acc_tab = self._build_accountant_mode()
            self.dec_tab = self._build_declarant_mode()
            self.tabs.addTab(self.my_tab, "Моя база")
            self.tabs.addTab(self.acc_tab, "У бухгалтера")
            self.tabs.addTab(self.dec_tab, "У декларанта")
            self.tabs.currentChanged.connect(self._on_cost_tab_changed)
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.addWidget(self.tabs)
        elif self.role == Role.ACCOUNTANT.value:
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            self.acc_mode = self._build_accountant_mode()
            layout.addWidget(self.acc_mode)
        else:
            layout = QVBoxLayout(self)
            layout.setContentsMargins(0, 0, 0, 0)
            self.dec_mode = self._build_declarant_mode()
            layout.addWidget(self.dec_mode)

    def _on_cost_tab_changed(self, _index: int) -> None:
        w = self.tabs.currentWidget()
        if w is not None and hasattr(w, "reload"):
            w.reload()

    def _build_declarant_mode(self) -> SectionView:
        lookup = {"counterparties": "/api/dictionaries/counterparties/options"}
        if self.role == Role.DIRECTOR.value:
            lookup["users"] = "/api/users"
        defaults = {
            "declarant_name": self.user.get("full_name") or "",
            "declarant_user_id": self.user.get("id"),
        }
        view = SectionView(
            self.api,
            "/api/cost/declarant",
            "/api/cost/declarant/date-tree",
            DECLARANT_TABLE_COLUMNS,
            declarant_fields_for_user(self.user),
            Section.COST.value,
            self.perms,
            use_dialog_form=True,
            stats_mode="declarant",
            lookup_sources=lookup,
            form_defaults=defaults,
        )
        return view

    def _build_aggregated(self, _title: str) -> QWidget:
        host = QWidget()
        tree = DateTreeWidget()
        table = DataTableWidget(show_create=True)
        columns = (
            DIRECTOR_AGGREGATED_COLUMNS
            if self.role == Role.DIRECTOR.value and _title == "Моя база"
            else AGGREGATED_COST_COLUMNS
        )
        table.set_columns(columns)
        table.set_context_delete_enabled(bool(self.perms.get(Section.COST.value, {}).get("can_delete")))
        stats = StatsBar()
        host.tree = tree
        host.table = table
        host.stats = stats
        host._year = host._month = host._day = None
        show_finance = self.role == Role.DIRECTOR.value and _title == "Моя база"
        card_mode_supported = show_finance
        cards = MyBaseCardsView(show_create=True) if card_mode_supported else None
        if cards is not None:
            cards.set_context_delete_enabled(
                bool(self.perms.get(Section.COST.value, {}).get("can_delete"))
            )
        host.cards = cards
        host._card_view = False

        def active_list():
            if host._card_view and cards is not None:
                return cards
            return table

        def reload(*, refresh_tree: bool = True):
            try:
                if refresh_tree:
                    tree.load_tree(self.api.get("/api/cost/aggregated/date-tree") or [])
                src = active_list()
                rows = self.api.list_with_filters(
                    "/api/cost/aggregated",
                    q=src.get_text_filter(),
                    sort_by=(table.sort_key or "created_at") if not host._card_view else "created_at",
                    sort_dir=table.sort_dir if not host._card_view else "desc",
                    year=host._year,
                    month=host._month,
                    day=host._day,
                    column_filters={},
                )
                table.set_rows(rows)
                if cards is not None:
                    cards.set_rows(rows)
            except ApiError as exc:
                QMessageBox.warning(self, "Ошибка", exc.message)

        def on_date(y, m, d):
            host._year, host._month, host._day = y, m, d
            reload(refresh_tree=False)

        def open_form(row: Optional[dict] = None):
            if row is None:
                row = active_list().selected_row()
            if not row:
                QMessageBox.information(self, "Форма", "Выберите строку таблицы")
                return
            dlg = AccountantFormDialog(self.api, self, show_director_finance=show_finance)
            if dlg.open_for_row(row):
                reload()

        def on_delete(row: dict):
            # удаляем бухгалтерскую запись, если есть, иначе декларантскую
            acc_id = row.get("accountant_id")
            dec_id = row.get("declarant_id") or row.get("id")
            reply = QMessageBox.question(
                self,
                "Подтверждение",
                "Удалить выбранную запись?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply != QMessageBox.StandardButton.Yes:
                return
            try:
                if acc_id:
                    self.api.delete(f"/api/cost/accountant/{acc_id}")
                elif dec_id:
                    self.api.delete(f"/api/cost/declarant/{dec_id}")
                reload()
            except ApiError as exc:
                QMessageBox.warning(self, "Ошибка", exc.message)

        def on_card_bkt(row: dict, value: float) -> None:
            acc_id = row.get("accountant_id")
            if not acc_id:
                return
            paid = dict(row.get("finance_paid") or {})
            unpaid = dict(row.get("finance_unpaid") or {})
            old_paid = float(paid.get("bkt") or 0)
            old_unpaid = float(unpaid.get("bkt") or 0)
            old_total = old_paid + old_unpaid
            if old_total > 1e-9:
                bkt_paid = value * (old_paid / old_total)
                bkt_unpaid = value - bkt_paid
            else:
                bkt_paid = 0.0
                bkt_unpaid = value
            try:
                self.api.put(
                    f"/api/cost/accountant/{acc_id}",
                    json_body={"bkt_paid": bkt_paid, "bkt_unpaid": bkt_unpaid},
                )
                paid["bkt"] = bkt_paid
                unpaid["bkt"] = bkt_unpaid
                row["finance_paid"] = paid
                row["finance_unpaid"] = unpaid
                row["bkt"] = value
            except ApiError as exc:
                QMessageBox.warning(self, "Ошибка", exc.message)
                reload(refresh_tree=False)

        def set_card_view(enabled: bool) -> None:
            if not card_mode_supported or cards is None:
                return
            host._card_view = bool(enabled)
            table.setVisible(not host._card_view)
            cards.setVisible(host._card_view)
            reload(refresh_tree=False)

        tree.filter_changed.connect(on_date)
        table.filter_requested.connect(reload)
        table.sort_changed.connect(lambda *_: reload())
        table.row_double_clicked.connect(open_form)
        table.create_clicked.connect(lambda: open_form())
        table.delete_requested.connect(on_delete)
        table.visible_rows_changed.connect(lambda rows: _update_cost_stats(stats, rows))
        if cards is not None:
            cards.filter_requested.connect(reload)
            cards.row_double_clicked.connect(open_form)
            cards.create_clicked.connect(lambda: open_form())
            cards.delete_requested.connect(on_delete)
            cards.visible_rows_changed.connect(lambda rows: _update_cost_stats(stats, rows))
            cards.bkt_changed.connect(on_card_bkt)
            cards.hide()
        host.reload = reload
        host.set_card_view = set_card_view

        right = QVBoxLayout()
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(0)
        right.addWidget(table, 1)
        if cards is not None:
            right.addWidget(cards, 1)
        right.addWidget(stats)
        right_w = QWidget()
        right_w.setLayout(right)

        split = QSplitter(Qt.Orientation.Horizontal)
        split.addWidget(tree)
        split.addWidget(right_w)
        split.setStretchFactor(0, 0)
        split.setStretchFactor(1, 1)
        tree.width_changed.connect(
            lambda w: split.setSizes([w, max(400, split.width() - w)])
        )
        lay = QVBoxLayout(host)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(split)
        host.splitter = split
        host.tree_widget = tree
        host._right_w = right_w
        host._right_lay = right
        host._root_lay = lay
        host._ult_enabled = False
        host._ult_widgets: list = []

        def set_bento_ult(enabled: bool) -> None:
            enabled = bool(enabled)
            if enabled == host._ult_enabled:
                return
            host._ult_enabled = enabled
            while lay.count():
                item = lay.takeAt(0)
                w = item.widget()
                if w is not None:
                    w.setParent(None)
            for w in host._ult_widgets:
                w.deleteLater()
            host._ult_widgets = []

            if not enabled:
                if stats.parent() is not right_w:
                    right.addWidget(stats)
                if tree.parent() is not split:
                    split.insertWidget(0, tree)
                if right_w.parent() is not split:
                    split.addWidget(right_w)
                split.show()
                lay.addWidget(split)
                return

            grid_host = QWidget()
            grid_host.setObjectName("bentoUltGrid")
            grid = QVBoxLayout(grid_host)
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setSpacing(20)
            row = QHBoxLayout()
            row.setSpacing(20)

            tree_card = BentoCard("Период", "today")
            tree_card.set_body_widget(tree)
            tree_card.setMinimumWidth(180)
            tree_card.setMaximumWidth(280)

            data_body = QWidget()
            dl = QVBoxLayout(data_body)
            dl.setContentsMargins(0, 0, 0, 0)
            dl.setSpacing(12)
            # content without stats
            if stats.parent() is right_w:
                right.removeWidget(stats)
            dl.addWidget(right_w, 1)
            data_card = BentoCard(
                "Моя база" if show_finance else "Данные",
                "description",
                hoverable=False,
            )
            data_card.set_body_widget(data_body)

            row.addWidget(tree_card, 0)
            row.addWidget(data_card, 1)
            grid.addLayout(row, 1)

            stats_card = BentoCard("Сводка", "money_bag")
            stats_card.set_body_widget(stats)
            stats_card.setMaximumHeight(150)
            grid.addWidget(stats_card, 0)

            host._ult_widgets = [grid_host, tree_card, data_card, stats_card, data_body]
            split.hide()
            lay.addWidget(grid_host)

        host.set_bento_ult = set_bento_ult
        return host

    def _build_accountant_mode(self) -> QWidget:
        return self._build_aggregated("Бухгалтер")

    def reload(self) -> None:
        if self.role == Role.DIRECTOR.value:
            for i in range(self.tabs.count()):
                w = self.tabs.widget(i)
                if hasattr(w, "reload"):
                    w.reload()
                elif isinstance(w, SectionView):
                    w.reload()
        elif self.role == Role.ACCOUNTANT.value:
            self.acc_mode.reload()
        else:
            self.dec_mode.reload()

    def set_my_base_card_view(self, enabled: bool) -> None:
        if self.role != Role.DIRECTOR.value:
            return
        if hasattr(self, "my_tab") and hasattr(self.my_tab, "set_card_view"):
            self.my_tab.set_card_view(enabled)

    def set_bento_ult(self, enabled: bool) -> None:
        def apply(w):
            if isinstance(w, SectionView):
                w.set_bento_ult(enabled)
            elif hasattr(w, "set_bento_ult"):
                w.set_bento_ult(enabled)

        if self.role == Role.DIRECTOR.value:
            for i in range(self.tabs.count()):
                apply(self.tabs.widget(i))
        elif self.role == Role.ACCOUNTANT.value:
            apply(self.acc_mode)
        else:
            apply(self.dec_mode)

    def set_show_date_tree(self, visible: bool) -> None:
        def apply(w):
            if isinstance(w, SectionView):
                w.set_show_date_tree(visible)
            elif hasattr(w, "tree_widget"):
                w.tree_widget.setVisible(visible)

        if self.role == Role.DIRECTOR.value:
            for i in range(self.tabs.count()):
                apply(self.tabs.widget(i))
        elif self.role == Role.ACCOUNTANT.value:
            apply(self.acc_mode)
        else:
            apply(self.dec_mode)
