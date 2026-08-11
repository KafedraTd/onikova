"""Director finance summary bar under accountant form (paid / unpaid rows)."""

from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
    QAbstractSpinBox,
)


def _fmt(value: float) -> str:
    return f"{value:,.2f}".replace(",", " ")


class _FinanceRow(QFrame):
    bkt_changed = Signal()

    def __init__(self, *, paid: bool, parent=None):
        super().__init__(parent)
        self.setObjectName("financeRowPaid" if paid else "financeRowUnpaid")
        self._labels: dict[str, QLabel] = {}
        row = QHBoxLayout(self)
        row.setContentsMargins(14, 10, 14, 10)
        row.setSpacing(0)

        def add_sep() -> None:
            sep = QFrame()
            sep.setObjectName("statsSep")
            sep.setFrameShape(QFrame.Shape.VLine)
            sep.setFixedWidth(1)
            sep.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
            row.addWidget(sep)

        def add_ro(key: str, title: str) -> None:
            block = QWidget()
            bl = QHBoxLayout(block)
            bl.setContentsMargins(12, 0, 12, 0)
            bl.setSpacing(8)
            cap = QLabel(title)
            cap.setObjectName("statsCaption")
            val = QLabel("0.00")
            val.setObjectName("statsValue")
            val.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            bl.addWidget(cap)
            bl.addWidget(val)
            self._labels[key] = val
            row.addWidget(block)

        keys = (
            ("dt", "ДТ"),
            ("services_out", "Услуги исх."),
            ("services_in", "Услуги вх."),
            ("tax_dt", "Налог за ДТ"),
            ("tax_services", "Налог за услуги"),
        )
        for i, (key, title) in enumerate(keys):
            if i:
                add_sep()
            add_ro(key, title)

        add_sep()
        bkt_block = QWidget()
        bbl = QHBoxLayout(bkt_block)
        bbl.setContentsMargins(12, 0, 12, 0)
        bbl.setSpacing(8)
        bkt_cap = QLabel("БКТ")
        bkt_cap.setObjectName("statsCaption")
        self.bkt = QDoubleSpinBox()
        self.bkt.setDecimals(2)
        self.bkt.setMaximum(10**12)
        self.bkt.setMinimum(-10**12)
        self.bkt.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.bkt.setFixedWidth(110)
        self.bkt.valueChanged.connect(lambda *_: self.bkt_changed.emit())
        bbl.addWidget(bkt_cap)
        bbl.addWidget(self.bkt)
        row.addWidget(bkt_block)

        add_sep()
        add_ro("profit", "Прибыль")
        row.addStretch(1)

    def set_values(
        self,
        *,
        dt: float,
        services_out: float,
        services_in: float,
        tax_dt: float,
        tax_services: float,
        profit: float,
    ) -> None:
        self._labels["dt"].setText(_fmt(dt))
        self._labels["services_out"].setText(_fmt(services_out))
        self._labels["services_in"].setText(_fmt(services_in))
        self._labels["tax_dt"].setText(_fmt(tax_dt))
        self._labels["tax_services"].setText(_fmt(tax_services))
        self._labels["profit"].setText(_fmt(profit))


class DirectorFinanceBar(QWidget):
    """Две строки: Оплачено (зелёная) / Не оплачено (красная)."""

    changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.paid_row = _FinanceRow(paid=True)
        self.unpaid_row = _FinanceRow(paid=False)
        self.paid_row.bkt_changed.connect(self.changed.emit)
        self.unpaid_row.bkt_changed.connect(self.changed.emit)
        outer = QFrame()
        outer.setObjectName("statsFrame")
        lay = QVBoxLayout(outer)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        lay.addWidget(self.paid_row)
        sep = QFrame()
        sep.setObjectName("statsSep")
        sep.setFixedHeight(1)
        sep.setFrameShape(QFrame.Shape.HLine)
        lay.addWidget(sep)
        lay.addWidget(self.unpaid_row)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 8, 0, 0)
        root.addWidget(outer)

    def set_bkt(self, paid: float, unpaid: float) -> None:
        self.paid_row.bkt.blockSignals(True)
        self.unpaid_row.bkt.blockSignals(True)
        self.paid_row.bkt.setValue(float(paid or 0))
        self.unpaid_row.bkt.setValue(float(unpaid or 0))
        self.paid_row.bkt.blockSignals(False)
        self.unpaid_row.bkt.blockSignals(False)

    def bkt_paid(self) -> float:
        return float(self.paid_row.bkt.value())

    def bkt_unpaid(self) -> float:
        return float(self.unpaid_row.bkt.value())

    def update_slice(self, *, paid: bool, **values) -> None:
        row = self.paid_row if paid else self.unpaid_row
        bkt = self.bkt_paid() if paid else self.bkt_unpaid()
        profit = (
            values["dt"]
            + values["services_out"]
            - values["services_in"]
            - values["tax_dt"]
            - values["tax_services"]
            - bkt
        )
        row.set_values(profit=profit, **values)
