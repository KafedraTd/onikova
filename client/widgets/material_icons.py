"""Material Symbols–style icons drawn with QPainter (no font dependency)."""

from __future__ import annotations

from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap


def _make_pixmap(size: int, color: QColor, draw) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(size / 24.0, size / 24.0)
    draw(painter, color)
    painter.end()
    return pm


_DRAWERS = None


def _drawers():
    global _DRAWERS
    if _DRAWERS is None:
        _DRAWERS = {
            "today": _draw_today,
            "folder": _draw_folder,
            "folder_check": _draw_folder_check,
            "folder_open": _draw_folder_open,
            "description": _draw_description,
            "filter_alt": _draw_filter_alt,
            "account_balance_wallet": _draw_wallet,
            "credit_card_heart": _draw_credit_card_heart,
            "beach_access": _draw_beach_access,
            "money_bag": _draw_money_bag,
            "menu": _draw_menu,
            "chevron_left": _draw_chevron_left,
            "chevron_right": _draw_chevron_right,
            "book": _draw_book,
            "person": _draw_person,
            "shield": _draw_shield,
        }
    return _DRAWERS


def icon(name: str, color: str | QColor = "#64748b", size: int = 18) -> QIcon:
    c = QColor(color) if isinstance(color, str) else color
    return QIcon(_make_pixmap(size, c, _drawers().get(name, _draw_folder)))


def paint_icon(painter: QPainter, name: str, rect: QRect, color: QColor) -> None:
    pm = _make_pixmap(max(rect.width(), rect.height()), color, _drawers().get(name, _draw_folder))
    painter.drawPixmap(rect, pm)


def _draw_today(p: QPainter, color: QColor) -> None:
    p.setPen(QPen(color, 1.6))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(QRectF(3.5, 5.5, 17, 15), 2, 2)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    p.drawRoundedRect(QRectF(3.5, 5.5, 17, 4.2), 2, 2)
    p.drawRoundedRect(QRectF(7, 3, 2.2, 4), 1, 1)
    p.drawRoundedRect(QRectF(14.8, 3, 2.2, 4), 1, 1)
    p.setBrush(QColor("#ffffff"))
    p.drawEllipse(QRectF(7, 12, 3, 3))
    p.drawEllipse(QRectF(14, 12, 3, 3))


def _draw_folder(p: QPainter, color: QColor) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    path = QPainterPath()
    path.moveTo(3, 8)
    path.lineTo(3, 19)
    path.cubicTo(3, 20.1, 3.9, 21, 5, 21)
    path.lineTo(19, 21)
    path.cubicTo(20.1, 21, 21, 20.1, 21, 19)
    path.lineTo(21, 10)
    path.cubicTo(21, 8.9, 20.1, 8, 19, 8)
    path.lineTo(11.5, 8)
    path.lineTo(9.5, 5.5)
    path.lineTo(5, 5.5)
    path.cubicTo(3.9, 5.5, 3, 6.4, 3, 7.5)
    path.closeSubpath()
    p.drawPath(path)


def _draw_folder_check(p: QPainter, color: QColor) -> None:
    _draw_folder(p, color)
    p.setPen(QPen(QColor("#ffffff"), 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    path = QPainterPath()
    path.moveTo(8.5, 14)
    path.lineTo(11, 16.5)
    path.lineTo(16.5, 11)
    p.drawPath(path)


def _draw_folder_open(p: QPainter, color: QColor) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    path = QPainterPath()
    path.moveTo(3, 8.5)
    path.lineTo(3, 19)
    path.cubicTo(3, 20.1, 3.9, 21, 5, 21)
    path.lineTo(18.5, 21)
    path.cubicTo(19.5, 21, 20.2, 20.2, 20, 19.2)
    path.lineTo(18, 11.5)
    path.cubicTo(17.8, 10.6, 17, 10, 16.1, 10)
    path.lineTo(11.2, 10)
    path.lineTo(9.4, 7.8)
    path.lineTo(5, 7.8)
    path.cubicTo(3.9, 7.8, 3, 8.7, 3, 9.8)
    path.closeSubpath()
    p.drawPath(path)


def _draw_description(p: QPainter, color: QColor) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    doc = QPainterPath()
    doc.moveTo(6, 2.5)
    doc.lineTo(14.2, 2.5)
    doc.lineTo(18, 6.3)
    doc.lineTo(18, 20.2)
    doc.cubicTo(18, 21.1, 17.3, 21.8, 16.4, 21.8)
    doc.lineTo(6, 21.8)
    doc.cubicTo(5.1, 21.8, 4.4, 21.1, 4.4, 20.2)
    doc.lineTo(4.4, 4.1)
    doc.cubicTo(4.4, 3.2, 5.1, 2.5, 6, 2.5)
    doc.closeSubpath()
    p.drawPath(doc)
    p.setBrush(QColor(255, 255, 255, 180))
    fold = QPainterPath()
    fold.moveTo(14.2, 2.5)
    fold.lineTo(14.2, 6.3)
    fold.lineTo(18, 6.3)
    fold.closeSubpath()
    p.drawPath(fold)
    p.setBrush(QColor("#ffffff"))
    p.drawRoundedRect(QRectF(7, 10, 8.5, 1.4), 0.5, 0.5)
    p.drawRoundedRect(QRectF(7, 13.5, 8.5, 1.4), 0.5, 0.5)
    p.drawRoundedRect(QRectF(7, 17, 6, 1.4), 0.5, 0.5)


def _draw_filter_alt(p: QPainter, color: QColor) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    path = QPainterPath()
    path.moveTo(4.25, 5.61)
    path.cubicTo(6.27, 8.2, 10, 13, 10, 13)
    path.lineTo(10, 19)
    path.cubicTo(10, 19.55, 10.45, 20, 11, 20)
    path.lineTo(13, 20)
    path.cubicTo(13.55, 20, 14, 19.55, 14, 19)
    path.lineTo(14, 13)
    path.cubicTo(14, 13, 17.72, 8.2, 19.74, 5.61)
    path.cubicTo(20.25, 4.95, 19.78, 4, 18.95, 4)
    path.lineTo(5.04, 4)
    path.cubicTo(4.21, 4, 3.74, 4.95, 4.25, 5.61)
    path.closeSubpath()
    p.drawPath(path)


def _draw_wallet(p: QPainter, color: QColor) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    p.drawRoundedRect(QRectF(3, 7, 18, 12), 2.2, 2.2)
    p.setBrush(QColor("#ffffff"))
    p.drawRoundedRect(QRectF(13.5, 10.5, 6.5, 5), 1.5, 1.5)
    p.setBrush(color)
    p.drawEllipse(QRectF(16.2, 11.8, 2.4, 2.4))
    p.drawRoundedRect(QRectF(5, 5, 12, 3.2), 1, 1)


def _draw_credit_card_heart(p: QPainter, color: QColor) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    p.drawRoundedRect(QRectF(2.5, 6, 19, 13), 2, 2)
    p.setBrush(QColor("#ffffff"))
    p.drawRect(QRectF(2.5, 9, 19, 2.4))
    heart = QPainterPath()
    heart.moveTo(12, 17.2)
    heart.cubicTo(8.2, 14.2, 7.2, 12.2, 9.0, 10.8)
    heart.cubicTo(10.2, 9.9, 11.5, 10.4, 12, 11.3)
    heart.cubicTo(12.5, 10.4, 13.8, 9.9, 15.0, 10.8)
    heart.cubicTo(16.8, 12.2, 15.8, 14.2, 12, 17.2)
    heart.closeSubpath()
    p.drawPath(heart)


def _draw_beach_access(p: QPainter, color: QColor) -> None:
    p.setPen(QPen(color, 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
    p.setBrush(Qt.BrushStyle.NoBrush)
    p.drawLine(7, 18, 17, 6)
    p.drawEllipse(QRectF(13.5, 3.5, 6, 6))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    p.drawEllipse(QRectF(4.5, 16.5, 5, 3.5))
    p.drawRoundedRect(QRectF(3, 19, 10, 1.6), 0.8, 0.8)


def _draw_money_bag(p: QPainter, color: QColor) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    bag = QPainterPath()
    bag.moveTo(8, 8)
    bag.cubicTo(6, 10, 5, 13, 5.5, 16.5)
    bag.cubicTo(6, 19.5, 8.5, 21.5, 12, 21.5)
    bag.cubicTo(15.5, 21.5, 18, 19.5, 18.5, 16.5)
    bag.cubicTo(19, 13, 18, 10, 16, 8)
    bag.closeSubpath()
    p.drawPath(bag)
    p.drawRoundedRect(QRectF(9, 4.5, 6, 4.5), 1.5, 1.5)
    p.setBrush(QColor("#ffffff"))
    p.drawRoundedRect(QRectF(10.8, 12.2, 2.4, 5.5), 0.8, 0.8)
    p.drawEllipse(QRectF(10.5, 10.2, 3, 3))


def _draw_menu(p: QPainter, color: QColor) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    for y in (7, 11.5, 16):
        p.drawRoundedRect(QRectF(5, y, 14, 2), 1, 1)


def _draw_chevron_left(p: QPainter, color: QColor) -> None:
    p.setPen(QPen(color, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    path = QPainterPath()
    path.moveTo(14, 6)
    path.lineTo(9, 12)
    path.lineTo(14, 18)
    p.drawPath(path)


def _draw_chevron_right(p: QPainter, color: QColor) -> None:
    p.setPen(QPen(color, 2.0, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    p.setBrush(Qt.BrushStyle.NoBrush)
    path = QPainterPath()
    path.moveTo(10, 6)
    path.lineTo(15, 12)
    path.lineTo(10, 18)
    p.drawPath(path)


def _draw_book(p: QPainter, color: QColor) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    p.drawRoundedRect(QRectF(5, 3.5, 14, 17), 1.8, 1.8)
    p.setBrush(QColor("#ffffff"))
    p.drawRect(QRectF(7.5, 3.5, 1.6, 17))
    p.drawRoundedRect(QRectF(10.5, 7, 6, 1.4), 0.5, 0.5)
    p.drawRoundedRect(QRectF(10.5, 10.5, 6, 1.4), 0.5, 0.5)


def _draw_person(p: QPainter, color: QColor) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    p.drawEllipse(QRectF(8, 4, 8, 8))
    body = QPainterPath()
    body.moveTo(5, 20)
    body.cubicTo(5, 14.5, 8, 13, 12, 13)
    body.cubicTo(16, 13, 19, 14.5, 19, 20)
    body.closeSubpath()
    p.drawPath(body)


def _draw_shield(p: QPainter, color: QColor) -> None:
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(color)
    path = QPainterPath()
    path.moveTo(12, 3)
    path.lineTo(19, 6)
    path.lineTo(19, 12)
    path.cubicTo(19, 17, 15.5, 20.5, 12, 21.5)
    path.cubicTo(8.5, 20.5, 5, 17, 5, 12)
    path.lineTo(5, 6)
    path.closeSubpath()
    p.drawPath(path)
