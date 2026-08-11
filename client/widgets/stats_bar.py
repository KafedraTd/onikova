from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QSizePolicy, QWidget


class StatsBar(QWidget):
    """Итоговая статистика по видимым строкам таблицы."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("statsBar")
        frame = QFrame()
        frame.setObjectName("statsFrame")
        self._labels: dict[str, QLabel] = {}
        row = QHBoxLayout(frame)
        row.setContentsMargins(18, 14, 18, 14)
        row.setSpacing(0)

        items = (
            ("rows", "Кол-во строк"),
            ("customers", "Кол-во заказчиков"),
            ("goods", "Кол-во товаров"),
            ("invoices", "Кол-во счетов"),
            ("total", "Итого"),
        )
        for i, (key, title) in enumerate(items):
            if i:
                sep = QFrame()
                sep.setObjectName("statsSep")
                sep.setFrameShape(QFrame.Shape.VLine)
                sep.setFixedWidth(1)
                sep.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
                row.addWidget(sep)

            block = QWidget()
            block.setObjectName("statsBlock")
            bl = QHBoxLayout(block)
            bl.setContentsMargins(14, 0, 14, 0)
            bl.setSpacing(8)
            caption = QLabel(title)
            caption.setObjectName("statsCaption")
            value = QLabel("0")
            value.setObjectName("statsValue")
            value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            bl.addWidget(caption)
            bl.addWidget(value)
            self._labels[key] = value
            row.addWidget(block)

        row.addStretch(1)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 0)
        layout.addWidget(frame)

    def update_stats(
        self,
        *,
        rows: int = 0,
        customers: int = 0,
        goods: int = 0,
        invoices: int = 0,
        total: float | int = 0,
    ) -> None:
        self._labels["rows"].setText(str(rows))
        self._labels["customers"].setText(str(customers))
        self._labels["goods"].setText(str(goods))
        self._labels["invoices"].setText(str(invoices))
        if isinstance(total, float) and not total.is_integer():
            self._labels["total"].setText(f"{total:,.2f}".replace(",", " "))
        else:
            self._labels["total"].setText(f"{int(total):,}".replace(",", " "))
