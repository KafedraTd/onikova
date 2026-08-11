"""Bento UI Ult. cards: glass-like compartments with shadow + hover lift."""

from __future__ import annotations

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from client.widgets.material_icons import icon as material_icon


class BentoCard(QFrame):
    """One Bento compartment: title (top-left), optional icon, padded body."""

    def __init__(
        self,
        title: str = "",
        icon_name: str | None = None,
        parent=None,
        *,
        padded: bool = True,
        hoverable: bool = True,
    ):
        super().__init__(parent)
        self.setObjectName("bentoUltCard")
        self._hoverable = hoverable
        self._lifted = False
        self._base_margins = (20, 18, 20, 18) if padded else (12, 12, 12, 12)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self._shadow = QGraphicsDropShadowEffect(self)
        self._shadow.setBlurRadius(28)
        self._shadow.setOffset(0, 8)
        self._shadow.setColor(QColor(0, 0, 0, 36))
        self.setGraphicsEffect(self._shadow)

        root = QVBoxLayout(self)
        root.setContentsMargins(*self._base_margins)
        root.setSpacing(12)

        self._header = QWidget()
        head = QHBoxLayout(self._header)
        head.setContentsMargins(0, 0, 0, 0)
        head.setSpacing(8)
        self.title_lbl = QLabel(title)
        self.title_lbl.setObjectName("bentoUltCardTitle")
        self.icon_lbl = QLabel()
        self.icon_lbl.setFixedSize(20, 20)
        if icon_name:
            self.icon_lbl.setPixmap(material_icon(icon_name, color="#86868b", size=18).pixmap(18, 18))
        else:
            self.icon_lbl.hide()
        head.addWidget(self.title_lbl, 1)
        head.addWidget(self.icon_lbl, 0, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignTop)
        if not title and not icon_name:
            self._header.hide()
        root.addWidget(self._header, 0)

        self.body = QWidget()
        self.body.setObjectName("bentoUltCardBody")
        self.body_lay = QVBoxLayout(self.body)
        self.body_lay.setContentsMargins(0, 0, 0, 0)
        self.body_lay.setSpacing(0)
        root.addWidget(self.body, 1)

        if hoverable:
            self.installEventFilter(self)

    def set_title(self, title: str) -> None:
        self.title_lbl.setText(title)
        self._header.setVisible(bool(title) or self.icon_lbl.isVisible())

    def set_body_widget(self, widget: QWidget) -> None:
        while self.body_lay.count():
            item = self.body_lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
        self.body_lay.addWidget(widget, 1)

    def eventFilter(self, obj, event):
        if obj is self and self._hoverable:
            if event.type() == QEvent.Type.Enter:
                self._set_lifted(True)
            elif event.type() == QEvent.Type.Leave:
                self._set_lifted(False)
        return super().eventFilter(obj, event)

    def _set_lifted(self, lifted: bool) -> None:
        if lifted == self._lifted:
            return
        self._lifted = lifted
        l, t, r, b = self._base_margins
        if lifted:
            self._shadow.setBlurRadius(40)
            self._shadow.setOffset(0, 12)
            self._shadow.setColor(QColor(0, 0, 0, 50))
            self.setProperty("lifted", True)
            self.layout().setContentsMargins(l, max(0, t - 2), r, b + 2)
        else:
            self._shadow.setBlurRadius(28)
            self._shadow.setOffset(0, 8)
            self._shadow.setColor(QColor(0, 0, 0, 36))
            self.setProperty("lifted", False)
            self.layout().setContentsMargins(l, t, r, b)
        self.style().unpolish(self)
        self.style().polish(self)


class BentoGridHost(QWidget):
    """Adaptive bento grid: 4→3→2 columns by width."""

    GAP = 20

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("bentoUltGrid")
        self._cells: list[tuple[QWidget, int, int]] = []
        self._cols = 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(self.GAP)
        self.grid.setVerticalSpacing(self.GAP)
        self.grid.setAlignment(Qt.AlignmentFlag.AlignTop)

    def clear_cells(self) -> None:
        while self.grid.count():
            item = self.grid.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
        self._cells.clear()
        self._cols = 0

    def add_cell(self, widget: QWidget, *, col_span: int = 1, row_span: int = 1) -> None:
        self._cells.append((widget, max(1, col_span), max(1, row_span)))
        self._cols = 0
        self._reflow()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._reflow()

    def _desired_cols(self) -> int:
        w = max(1, self.width())
        if w < 900:
            return 2
        if w < 1200:
            return 3
        return 4

    def _reflow(self) -> None:
        if not self._cells:
            return
        cols = self._desired_cols()
        if cols == self._cols and self.grid.count() == len(self._cells):
            return
        self._cols = cols
        while self.grid.count():
            self.grid.takeAt(0)
        r = c = 0
        for widget, col_span, row_span in self._cells:
            span = min(col_span, cols)
            if c + span > cols:
                r += 1
                c = 0
            self.grid.addWidget(widget, r, c, row_span, span)
            c += span
            if c >= cols:
                r += 1
                c = 0
        for i in range(cols):
            self.grid.setColumnStretch(i, 1)
