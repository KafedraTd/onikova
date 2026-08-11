"""Bento UI Ult. stylesheet — modular glass cards (layout applied in widgets)."""

from __future__ import annotations

from client.theme import _CALENDAR_QSS

BENTO_ULT_STYLESHEET = """
QWidget {
    color: #1d1d1f;
    font-size: 13px;
}
QMainWindow, QDialog, QWidget#bentoUltRoot {
    background-color: #e8e8ed;
}
QToolTip {
    background-color: #1d1d1f;
    color: #f5f5f7;
    border: none;
    padding: 8px 10px;
    border-radius: 12px;
}
QMenuBar {
    background-color: rgba(255, 255, 255, 180);
    border-bottom: 1px solid rgba(0, 0, 0, 0.06);
    padding: 6px 10px;
}
QMenuBar::item {
    background: transparent;
    padding: 6px 12px;
    border-radius: 12px;
}
QMenuBar::item:selected {
    background-color: rgba(0, 0, 0, 0.06);
}
QMenu {
    background-color: rgba(255, 255, 255, 245);
    border: 1px solid rgba(0, 0, 0, 0.08);
    border-radius: 16px;
    padding: 8px;
}
QMenu::item {
    padding: 8px 28px 8px 12px;
    border-radius: 12px;
}
QMenu::item:selected {
    background-color: #eef2ff;
    color: #3730a3;
}
QStatusBar {
    background: rgba(255, 255, 255, 200);
    border-top: 1px solid rgba(0, 0, 0, 0.06);
    color: #6e6e73;
}
QWidget#collapsibleSidebar {
    background-color: transparent;
}
QFrame#sidebarPanel {
    background-color: transparent;
    border: none;
}
QFrame#sidebarItem {
    background-color: transparent;
    border-radius: 14px;
}
QFrame#sidebarItem:hover {
    background-color: rgba(0, 0, 0, 0.05);
}
QFrame#sidebarItemSelected {
    background-color: rgba(0, 113, 227, 0.12);
    border-radius: 14px;
}
QLabel#sidebarItemText {
    color: #1d1d1f;
    font-size: 13px;
}
QFrame#sidebarItemSelected QLabel#sidebarItemText {
    color: #0071e3;
    font-weight: 700;
}
QFrame#sidebarSeparator {
    background-color: rgba(0, 0, 0, 0.12);
    border: none;
    min-height: 3px;
    max-height: 3px;
}
QToolButton#sidebarToggle {
    border: none;
    padding: 4px;
    border-radius: 12px;
}
QToolButton#sidebarToggle:hover {
    background-color: rgba(0, 0, 0, 0.06);
}
QFrame#bentoUltCard {
    background-color: rgba(255, 255, 255, 235);
    border: 1px solid rgba(255, 255, 255, 0.7);
    border-radius: 22px;
}
QFrame#bentoUltCard[lifted="true"] {
    background-color: rgba(255, 255, 255, 250);
    border: 1px solid rgba(0, 113, 227, 0.25);
}
QLabel#bentoUltCardTitle {
    color: #6e6e73;
    font-size: 12px;
    font-weight: 700;
}
QWidget#bentoUltCardBody, QWidget#bentoUltGrid {
    background: transparent;
}
QPushButton {
    background-color: rgba(255, 255, 255, 230);
    border: 1px solid rgba(0, 0, 0, 0.08);
    border-radius: 14px;
    padding: 8px 16px;
    min-height: 20px;
}
QPushButton:hover {
    background-color: #ffffff;
}
QPushButton:pressed {
    background-color: #f0f0f2;
}
QPushButton:disabled {
    color: #aeaeb2;
    background-color: rgba(245, 245, 247, 0.8);
}
QPushButton#primaryButton,
QPushButton[cssClass="primary"] {
    background-color: #0071e3;
    color: #ffffff;
    border: 1px solid #0071e3;
    font-weight: 700;
}
QPushButton#primaryButton:hover {
    background-color: #0077ed;
}
QPushButton#dangerButton {
    color: #c41e3a;
    border: 1px solid #f5c6cb;
}
QToolButton {
    background: transparent;
    border: none;
    border-radius: 12px;
    color: #6e6e73;
}
QToolButton:hover {
    background-color: rgba(0, 0, 0, 0.06);
}
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QDateEdit, QComboBox {
    background-color: rgba(255, 255, 255, 240);
    border: 1px solid rgba(0, 0, 0, 0.08);
    border-radius: 14px;
    padding: 7px 12px;
    selection-background-color: #c7d2fe;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus,
QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QComboBox:focus {
    border: 1px solid #0071e3;
}
QComboBox QAbstractItemView {
    background: #ffffff;
    border: 1px solid rgba(0, 0, 0, 0.08);
    border-radius: 14px;
    selection-background-color: #eef2ff;
    outline: none;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid rgba(0, 0, 0, 0.12);
    border-radius: 6px;
    background: #ffffff;
}
QCheckBox::indicator:checked {
    background-color: #0071e3;
    border-color: #0071e3;
}
QTableWidget, QTableView, QTreeView {
    background-color: rgba(255, 255, 255, 200);
    alternate-background-color: rgba(245, 245, 247, 0.7);
    border: 1px solid rgba(0, 0, 0, 0.06);
    border-radius: 18px;
    gridline-color: rgba(0, 0, 0, 0.05);
    outline: none;
    selection-background-color: #e8f1ff;
}
QHeaderView::section {
    background-color: rgba(245, 245, 247, 0.95);
    color: #6e6e73;
    border: none;
    border-right: 1px solid rgba(0, 0, 0, 0.05);
    border-bottom: 1px solid rgba(0, 0, 0, 0.06);
    padding: 10px 12px;
    font-weight: 700;
}
QFrame#lookupPopup, QFrame#datePopup {
    background: rgba(255, 255, 255, 245);
    border: 1px solid rgba(0, 0, 0, 0.08);
    border-radius: 16px;
}
QGroupBox {
    background-color: rgba(255, 255, 255, 220);
    border: 1px solid rgba(0, 0, 0, 0.06);
    border-radius: 20px;
    margin-top: 14px;
    padding: 14px 12px 12px 12px;
    font-weight: 700;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 16px;
    padding: 0 8px;
    color: #6e6e73;
}
QTabWidget::pane {
    border: 1px solid rgba(0, 0, 0, 0.06);
    border-radius: 20px;
    background: rgba(255, 255, 255, 220);
    top: -1px;
}
QTabBar::tab {
    background: rgba(245, 245, 247, 0.9);
    border: 1px solid rgba(0, 0, 0, 0.06);
    border-bottom: none;
    padding: 9px 16px;
    margin-right: 6px;
    border-top-left-radius: 14px;
    border-top-right-radius: 14px;
    color: #6e6e73;
}
QTabBar::tab:selected {
    background: rgba(255, 255, 255, 245);
    color: #1d1d1f;
    font-weight: 700;
}
QSplitter::handle {
    background: transparent;
}
QSplitter::handle:horizontal { width: 16px; }
QSplitter::handle:vertical { height: 16px; }
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 4px;
}
QScrollBar::handle:vertical {
    background: rgba(0, 0, 0, 0.18);
    border-radius: 5px;
    min-height: 30px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 4px;
}
QScrollBar::handle:horizontal {
    background: rgba(0, 0, 0, 0.18);
    border-radius: 5px;
    min-width: 30px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QLabel#pageTitle {
    color: #1d1d1f;
    font-size: 20px;
    font-weight: 800;
}
QLabel#pageSubtitle {
    color: #6e6e73;
    font-size: 12px;
    font-weight: 600;
}
QWidget#statsBar { background: transparent; }
QFrame#statsFrame {
    background-color: transparent;
    border: none;
}
QFrame#statsSep {
    background-color: rgba(0, 0, 0, 0.08);
    max-width: 1px;
}
QLabel#statsCaption {
    color: #6e6e73;
    font-size: 12px;
    font-weight: 600;
}
QLabel#statsValue {
    color: #1d1d1f;
    font-size: 22px;
    font-weight: 800;
    min-width: 28px;
}
QFrame#statsFrameSecondary {
    background-color: rgba(245, 245, 247, 0.8);
    border: 1px solid rgba(0, 0, 0, 0.05);
    border-radius: 16px;
}
QLabel#declarantNoteBanner {
    color: #5b21b6;
    background-color: rgba(245, 243, 255, 0.95);
    border: 1px solid #e9d5ff;
    border-radius: 16px;
    padding: 12px 16px;
}
QFrame#rebillBlock {
    background-color: rgba(255, 255, 255, 235);
    border: 1px solid rgba(0, 0, 0, 0.06);
    border-radius: 20px;
    min-width: 260px;
    max-width: 320px;
}
QFrame#rebillBlockSelected {
    background-color: rgba(255, 255, 255, 250);
    border: 2px solid #0071e3;
    border-radius: 20px;
    min-width: 260px;
    max-width: 320px;
}
QComboBox#paymentStatusPaid {
    background-color: #ecfdf3;
    color: #166534;
    border: 1px solid #bbf7d0;
    font-weight: 700;
    border-radius: 14px;
}
QComboBox#paymentStatusUnpaid {
    background-color: #fef2f2;
    color: #b91c1c;
    border: 1px solid #fecaca;
    font-weight: 700;
    border-radius: 14px;
}
QFrame#financeRowPaid {
    background-color: rgba(236, 253, 243, 0.95);
    border: 1px solid #bbf7d0;
    border-radius: 16px;
}
QFrame#financeRowUnpaid {
    background-color: rgba(254, 242, 242, 0.95);
    border: 1px solid #fecaca;
    border-radius: 16px;
}
QFrame#myBaseCard {
    background-color: rgba(255, 255, 255, 235);
    border: 1px solid rgba(0, 0, 0, 0.06);
    border-radius: 22px;
    min-width: 720px;
    max-width: 900px;
}
QFrame#myBaseCardSelected {
    background-color: rgba(255, 255, 255, 250);
    border: 2px solid #0071e3;
    border-radius: 22px;
    min-width: 720px;
    max-width: 900px;
}
QFrame#myBaseInnerBlock {
    background-color: rgba(245, 245, 247, 0.9);
    border: 1px solid rgba(0, 0, 0, 0.05);
    border-radius: 18px;
}
QLabel#myBaseBlockTitle {
    color: #1d1d1f;
    font-size: 13px;
    font-weight: 800;
}
QLabel#myBaseFieldCaption {
    color: #6e6e73;
    font-size: 11px;
    font-weight: 600;
}
QLabel#myBaseFieldValue {
    color: #1d1d1f;
    font-weight: 800;
    font-size: 14px;
}
QDoubleSpinBox#myBaseBktEdit {
    font-weight: 800;
    background: rgba(255, 255, 255, 245);
    border: 1px solid rgba(0, 0, 0, 0.08);
    border-radius: 12px;
    min-height: 22px;
}
QListWidget {
    background-color: transparent;
    border: none;
    outline: none;
}
QPushButton#updateIndicatorButton {
    background: rgba(255, 255, 255, 220);
    border: 1px solid rgba(0, 0, 0, 0.08);
    border-radius: 12px;
    padding: 4px 12px;
    margin: 2px 8px;
    color: #6e6e73;
    font-size: 12px;
    font-weight: 700;
}
QPushButton#updateIndicatorButton[updateState="ok"] {
    border-color: #86efac;
    color: #166534;
    background: #f0fdf4;
}
QPushButton#updateIndicatorButton[updateState="available"] {
    border-color: #fdba74;
    color: #9a3412;
    background: #fff7ed;
}
QPushButton#updateIndicatorButton[updateState="error"],
QPushButton#updateIndicatorButton[updateState="checking"] {
    border-color: rgba(0, 0, 0, 0.08);
    color: #6e6e73;
}
""" + _CALENDAR_QSS
