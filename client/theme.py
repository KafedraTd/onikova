"""UI themes: default Fusion QSS + optional Bento UI skin (layout unchanged)."""

from __future__ import annotations

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

# Shared pieces that must stay identical across themes (calendar digit sizing).
_CALENDAR_QSS = """
QCalendarWidget {
    background: #ffffff;
    border: none;
}
QCalendarWidget QWidget#qt_calendar_navigationbar {
    background: #f5f5f7;
    border: none;
    min-height: 32px;
}
QCalendarWidget QToolButton {
    background: transparent;
    border: none;
    border-radius: 8px;
    color: #1d1d1f;
    padding: 4px 8px;
    min-width: 48px;
}
QCalendarWidget QToolButton:hover {
    background: #e8e8ed;
}
QCalendarWidget QAbstractItemView:enabled {
    font-size: 13px;
    color: #1d1d1f;
    selection-background-color: #dbeafe;
    selection-color: #1e40af;
    outline: none;
    padding: 0;
}
QCalendarWidget QTableView {
    border: none;
    outline: none;
    alternate-background-color: #ffffff;
}
QCalendarWidget QTableView::item {
    padding: 0px;
    margin: 0px;
    min-width: 28px;
    min-height: 22px;
}
"""

APP_STYLESHEET = """
/* —— Base —— */
QWidget {
    color: #0f172a;
    font-size: 13px;
}
QMainWindow, QDialog {
    background-color: #f1f5f9;
}
QToolTip {
    background-color: #0f172a;
    color: #f8fafc;
    border: none;
    padding: 6px 8px;
    border-radius: 6px;
}

/* —— Menu / status —— */
QMenuBar {
    background-color: #ffffff;
    border-bottom: 1px solid #e2e8f0;
    padding: 4px 8px;
}
QMenuBar::item {
    background: transparent;
    padding: 6px 10px;
    border-radius: 6px;
}
QMenuBar::item:selected {
    background-color: #e2e8f0;
}
QMenu {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    padding: 6px;
}
QMenu::item {
    padding: 8px 28px 8px 12px;
    border-radius: 6px;
}
QMenu::item:selected {
    background-color: #eff6ff;
    color: #1d4ed8;
}
QStatusBar {
    background: #ffffff;
    border-top: 1px solid #e2e8f0;
    color: #64748b;
}

/* —— Sidebar nav —— */
QWidget#collapsibleSidebar {
    background-color: transparent;
}
QFrame#sidebarPanel {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
}
QFrame#sidebarItem {
    background-color: transparent;
    border-radius: 8px;
}
QFrame#sidebarItem:hover {
    background-color: #f1f5f9;
}
QFrame#sidebarItemSelected {
    background-color: #dbeafe;
    border-radius: 8px;
}
QLabel#sidebarItemText {
    color: #0f172a;
    font-size: 13px;
}
QFrame#sidebarItemSelected QLabel#sidebarItemText {
    color: #1e40af;
    font-weight: 600;
}
QFrame#sidebarSeparator {
    background-color: #94a3b8;
    border: none;
    min-height: 3px;
    max-height: 3px;
}
QToolButton#sidebarToggle {
    border: none;
    padding: 4px;
    border-radius: 6px;
}
QToolButton#sidebarToggle:hover {
    background-color: #f1f5f9;
}
QListWidget {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    outline: none;
    padding: 6px;
}
QListWidget::item {
    padding: 10px 12px;
    margin: 2px 0;
    border-radius: 8px;
}
QListWidget::item:hover {
    background-color: #f1f5f9;
}
QListWidget::item:selected {
    background-color: #dbeafe;
    color: #1e40af;
    font-weight: 600;
}

/* —— Buttons —— */
QPushButton {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 7px 14px;
    min-height: 20px;
}
QPushButton:hover {
    background-color: #f8fafc;
    border-color: #94a3b8;
}
QPushButton:pressed {
    background-color: #e2e8f0;
}
QPushButton:disabled {
    color: #94a3b8;
    background-color: #f1f5f9;
    border-color: #e2e8f0;
}
QPushButton#primaryButton,
QPushButton[cssClass="primary"] {
    background-color: #2563eb;
    color: #ffffff;
    border: 1px solid #1d4ed8;
    font-weight: 600;
}
QPushButton#primaryButton:hover,
QPushButton[cssClass="primary"]:hover {
    background-color: #1d4ed8;
}
QPushButton#dangerButton {
    background-color: #ffffff;
    color: #b91c1c;
    border: 1px solid #fecaca;
}
QPushButton#dangerButton:hover {
    background-color: #fef2f2;
}
QToolButton {
    background: transparent;
    border: none;
    border-radius: 6px;
    padding: 2px 6px;
    color: #64748b;
}
QToolButton:hover {
    background-color: #e2e8f0;
    color: #0f172a;
}

/* —— Inputs —— */
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QDateEdit, QComboBox {
    background-color: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 6px 10px;
    selection-background-color: #bfdbfe;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus,
QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QComboBox:focus {
    border: 1px solid #2563eb;
}
QLineEdit:disabled, QTextEdit:disabled, QComboBox:disabled {
    background-color: #f8fafc;
    color: #94a3b8;
}
QComboBox::drop-down {
    border: none;
    width: 28px;
}
QComboBox QAbstractItemView {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
    selection-background-color: #dbeafe;
    selection-color: #1e40af;
    outline: none;
    padding: 4px;
}
QCheckBox {
    spacing: 8px;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #cbd5e1;
    border-radius: 4px;
    background: #ffffff;
}
QCheckBox::indicator:checked {
    background-color: #2563eb;
    border-color: #1d4ed8;
}

/* —— Tables —— */
QTableWidget, QTableView, QTreeView {
    background-color: #ffffff;
    alternate-background-color: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    gridline-color: #e2e8f0;
    outline: none;
    selection-background-color: #dbeafe;
    selection-color: #0f172a;
}
QHeaderView::section {
    background-color: #f8fafc;
    color: #475569;
    border: none;
    border-right: 1px solid #e2e8f0;
    border-bottom: 1px solid #e2e8f0;
    padding: 8px 10px;
    font-weight: 600;
}
QTableWidget::item, QTableView::item {
    padding: 4px 8px;
}
QTableWidget::item:selected, QTableView::item:selected {
    background-color: #dbeafe;
}

QFrame#lookupPopup, QFrame#datePopup {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
}

/* —— Group / tabs / splitter —— */
QGroupBox {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    margin-top: 12px;
    padding: 12px 10px 10px 10px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #334155;
}
QTabWidget::pane {
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    background: #ffffff;
    top: -1px;
}
QTabBar::tab {
    background: #f1f5f9;
    border: 1px solid #e2e8f0;
    border-bottom: none;
    padding: 8px 14px;
    margin-right: 4px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    color: #64748b;
}
QTabBar::tab:selected {
    background: #ffffff;
    color: #0f172a;
    font-weight: 600;
}
QTabBar::tab:hover:!selected {
    background: #e2e8f0;
}
QSplitter::handle {
    background: #e2e8f0;
}
QSplitter::handle:horizontal { width: 2px; }
QSplitter::handle:vertical { height: 2px; }

/* —— Scrollbars —— */
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #cbd5e1;
    border-radius: 5px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover { background: #94a3b8; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 2px;
}
QScrollBar::handle:horizontal {
    background: #cbd5e1;
    border-radius: 5px;
    min-width: 30px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

/* —— Labels —— */
QLabel#pageTitle {
    color: #0f172a;
    font-size: 18px;
    font-weight: 700;
}
QLabel#pageSubtitle {
    color: #64748b;
    font-size: 12px;
}

/* —— Stats bar —— */
QWidget#statsBar {
    background: transparent;
}
QFrame#statsFrame {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
}
QFrame#statsSep {
    background-color: #e2e8f0;
    max-width: 1px;
}
QLabel#statsCaption {
    color: #64748b;
    font-size: 12px;
    font-weight: 500;
}
QLabel#statsValue {
    color: #0f172a;
    font-size: 15px;
    font-weight: 700;
    min-width: 28px;
}
QFrame#statsFrameSecondary {
    background-color: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
}
QFrame#statsSepSecondary {
    background-color: #e2e8f0;
    max-width: 1px;
}
QLabel#statsCaptionSecondary {
    color: #94a3b8;
    font-size: 11px;
    font-weight: 500;
}
QLabel#statsValueSecondary {
    color: #475569;
    font-size: 13px;
    font-weight: 600;
    min-width: 24px;
}
QLabel#declarantNoteBanner {
    color: #6d28d9;
    background-color: #f5f3ff;
    border: 1px solid #ddd6fe;
    border-radius: 8px;
    padding: 10px 14px;
    font-size: 13px;
    font-weight: 500;
}
QFrame#rebillBlock {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    min-width: 260px;
    max-width: 320px;
}
QFrame#rebillBlockSelected {
    background-color: #ffffff;
    border: 2px solid #2563eb;
    border-radius: 10px;
    min-width: 260px;
    max-width: 320px;
}
QComboBox#paymentStatusPaid {
    background-color: #e8f5e9;
    color: #1b5e20;
    border: 1px solid #a5d6a7;
    font-weight: 700;
}
QComboBox#paymentStatusUnpaid {
    background-color: #ffebee;
    color: #b71c1c;
    border: 1px solid #ef9a9a;
    font-weight: 700;
}
QFrame#financeRowPaid {
    background-color: #e8f5e9;
    border: none;
    border-radius: 0;
}
QFrame#financeRowUnpaid {
    background-color: #ffebee;
    border: none;
    border-radius: 0;
}
QFrame#myBaseCard {
    background-color: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    min-width: 720px;
    max-width: 900px;
}
QFrame#myBaseCardSelected {
    background-color: #ffffff;
    border: 2px solid #2563eb;
    border-radius: 10px;
    min-width: 720px;
    max-width: 900px;
}
QFrame#myBaseInnerBlock {
    background-color: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 8px;
}
QLabel#myBaseBlockTitle {
    color: #0f172a;
    font-size: 13px;
    font-weight: 700;
    padding: 0;
    margin: 0;
}
QLabel#myBaseFieldCaption {
    color: #64748b;
    font-size: 11px;
    font-weight: 500;
}
QLabel#myBaseFieldValue {
    color: #0f172a;
    font-weight: 700;
}
QDoubleSpinBox#myBaseBktEdit {
    font-weight: 700;
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 4px;
    padding: 2px 4px;
    min-height: 22px;
}

/* —— Update indicator (menu corner) —— */
QPushButton#updateIndicatorButton {
    background: transparent;
    border: 1px solid #cbd5e1;
    border-radius: 8px;
    padding: 4px 10px;
    margin: 2px 8px;
    color: #475569;
    font-size: 12px;
    font-weight: 600;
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
    font-weight: 700;
}
QPushButton#updateIndicatorButton[updateState="error"],
QPushButton#updateIndicatorButton[updateState="checking"] {
    border-color: #e2e8f0;
    color: #64748b;
    background: #f8fafc;
}
""" + _CALENDAR_QSS


BENTO_STYLESHEET = """
/* Bento UI — compartment look; sizes/paddings match default to keep layout */
QWidget {
    color: #1d1d1f;
    font-size: 13px;
}
QMainWindow, QDialog {
    background-color: #f5f5f7;
}
QToolTip {
    background-color: #1d1d1f;
    color: #f5f5f7;
    border: none;
    padding: 6px 8px;
    border-radius: 10px;
}

QMenuBar {
    background-color: rgba(255, 255, 255, 0.92);
    border-bottom: 1px solid #d2d2d7;
    padding: 4px 8px;
}
QMenuBar::item {
    background: transparent;
    padding: 6px 10px;
    border-radius: 10px;
}
QMenuBar::item:selected {
    background-color: #e8e8ed;
}
QMenu {
    background-color: #ffffff;
    border: 1px solid #d2d2d7;
    border-radius: 14px;
    padding: 6px;
}
QMenu::item {
    padding: 8px 28px 8px 12px;
    border-radius: 10px;
}
QMenu::item:selected {
    background-color: #f0f4ff;
    color: #1d4ed8;
}
QStatusBar {
    background: #ffffff;
    border-top: 1px solid #d2d2d7;
    color: #86868b;
}

QWidget#collapsibleSidebar {
    background-color: transparent;
}
QFrame#sidebarPanel {
    background-color: #ffffff;
    border: 1px solid #d2d2d7;
    border-radius: 18px;
}
QFrame#sidebarItem {
    background-color: transparent;
    border-radius: 12px;
}
QFrame#sidebarItem:hover {
    background-color: #f5f5f7;
}
QFrame#sidebarItemSelected {
    background-color: #eef2ff;
    border-radius: 12px;
}
QLabel#sidebarItemText {
    color: #1d1d1f;
    font-size: 13px;
}
QFrame#sidebarItemSelected QLabel#sidebarItemText {
    color: #3730a3;
    font-weight: 600;
}
QFrame#sidebarSeparator {
    background-color: #d2d2d7;
    border: none;
    min-height: 3px;
    max-height: 3px;
}
QToolButton#sidebarToggle {
    border: none;
    padding: 4px;
    border-radius: 10px;
}
QToolButton#sidebarToggle:hover {
    background-color: #e8e8ed;
}
QListWidget {
    background-color: #ffffff;
    border: 1px solid #d2d2d7;
    border-radius: 18px;
    outline: none;
    padding: 6px;
}
QListWidget::item {
    padding: 10px 12px;
    margin: 2px 0;
    border-radius: 12px;
}
QListWidget::item:hover {
    background-color: #f5f5f7;
}
QListWidget::item:selected {
    background-color: #eef2ff;
    color: #3730a3;
    font-weight: 600;
}

QPushButton {
    background-color: #ffffff;
    border: 1px solid #d2d2d7;
    border-radius: 12px;
    padding: 7px 14px;
    min-height: 20px;
}
QPushButton:hover {
    background-color: #f5f5f7;
    border-color: #aeaeb2;
}
QPushButton:pressed {
    background-color: #e8e8ed;
}
QPushButton:disabled {
    color: #aeaeb2;
    background-color: #f5f5f7;
    border-color: #e5e5ea;
}
QPushButton#primaryButton,
QPushButton[cssClass="primary"] {
    background-color: #0071e3;
    color: #ffffff;
    border: 1px solid #0071e3;
    font-weight: 600;
}
QPushButton#primaryButton:hover,
QPushButton[cssClass="primary"]:hover {
    background-color: #0077ed;
}
QPushButton#dangerButton {
    background-color: #ffffff;
    color: #c41e3a;
    border: 1px solid #f5c6cb;
}
QPushButton#dangerButton:hover {
    background-color: #fff5f5;
}
QToolButton {
    background: transparent;
    border: none;
    border-radius: 10px;
    padding: 2px 6px;
    color: #86868b;
}
QToolButton:hover {
    background-color: #e8e8ed;
    color: #1d1d1f;
}

QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QDateEdit, QComboBox {
    background-color: #ffffff;
    border: 1px solid #d2d2d7;
    border-radius: 12px;
    padding: 6px 10px;
    selection-background-color: #c7d2fe;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus,
QSpinBox:focus, QDoubleSpinBox:focus, QDateEdit:focus, QComboBox:focus {
    border: 1px solid #0071e3;
}
QLineEdit:disabled, QTextEdit:disabled, QComboBox:disabled {
    background-color: #f5f5f7;
    color: #aeaeb2;
}
QComboBox::drop-down {
    border: none;
    width: 28px;
}
QComboBox QAbstractItemView {
    background: #ffffff;
    border: 1px solid #d2d2d7;
    border-radius: 12px;
    selection-background-color: #eef2ff;
    selection-color: #3730a3;
    outline: none;
    padding: 4px;
}
QCheckBox {
    spacing: 8px;
}
QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 1px solid #d2d2d7;
    border-radius: 5px;
    background: #ffffff;
}
QCheckBox::indicator:checked {
    background-color: #0071e3;
    border-color: #0071e3;
}

QTableWidget, QTableView, QTreeView {
    background-color: #ffffff;
    alternate-background-color: #fafafa;
    border: 1px solid #d2d2d7;
    border-radius: 18px;
    gridline-color: #e8e8ed;
    outline: none;
    selection-background-color: #eef2ff;
    selection-color: #1d1d1f;
}
QHeaderView::section {
    background-color: #f5f5f7;
    color: #6e6e73;
    border: none;
    border-right: 1px solid #e8e8ed;
    border-bottom: 1px solid #e8e8ed;
    padding: 8px 10px;
    font-weight: 600;
}
QTableWidget::item, QTableView::item {
    padding: 4px 8px;
}
QTableWidget::item:selected, QTableView::item:selected {
    background-color: #eef2ff;
}

QFrame#lookupPopup, QFrame#datePopup {
    background: #ffffff;
    border: 1px solid #d2d2d7;
    border-radius: 14px;
}

QGroupBox {
    background-color: #ffffff;
    border: 1px solid #d2d2d7;
    border-radius: 18px;
    margin-top: 12px;
    padding: 12px 10px 10px 10px;
    font-weight: 600;
}
QGroupBox::title {
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: #6e6e73;
}
QTabWidget::pane {
    border: 1px solid #d2d2d7;
    border-radius: 18px;
    background: #ffffff;
    top: -1px;
}
QTabBar::tab {
    background: #f5f5f7;
    border: 1px solid #d2d2d7;
    border-bottom: none;
    padding: 8px 14px;
    margin-right: 4px;
    border-top-left-radius: 12px;
    border-top-right-radius: 12px;
    color: #86868b;
}
QTabBar::tab:selected {
    background: #ffffff;
    color: #1d1d1f;
    font-weight: 600;
}
QTabBar::tab:hover:!selected {
    background: #e8e8ed;
}
QSplitter::handle {
    background: #e8e8ed;
}
QSplitter::handle:horizontal { width: 2px; }
QSplitter::handle:vertical { height: 2px; }

QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 2px;
}
QScrollBar::handle:vertical {
    background: #c7c7cc;
    border-radius: 5px;
    min-height: 30px;
}
QScrollBar::handle:vertical:hover { background: #aeaeb2; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar:horizontal {
    background: transparent;
    height: 10px;
    margin: 2px;
}
QScrollBar::handle:horizontal {
    background: #c7c7cc;
    border-radius: 5px;
    min-width: 30px;
}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }

QLabel#pageTitle {
    color: #1d1d1f;
    font-size: 18px;
    font-weight: 700;
}
QLabel#pageSubtitle {
    color: #86868b;
    font-size: 12px;
}

QWidget#statsBar {
    background: transparent;
}
QFrame#statsFrame {
    background-color: #ffffff;
    border: 1px solid #d2d2d7;
    border-radius: 18px;
}
QFrame#statsSep {
    background-color: #e8e8ed;
    max-width: 1px;
}
QLabel#statsCaption {
    color: #86868b;
    font-size: 12px;
    font-weight: 500;
}
QLabel#statsValue {
    color: #1d1d1f;
    font-size: 15px;
    font-weight: 700;
    min-width: 28px;
}
QFrame#statsFrameSecondary {
    background-color: #f5f5f7;
    border: 1px solid #d2d2d7;
    border-radius: 14px;
}
QFrame#statsSepSecondary {
    background-color: #e8e8ed;
    max-width: 1px;
}
QLabel#statsCaptionSecondary {
    color: #aeaeb2;
    font-size: 11px;
    font-weight: 500;
}
QLabel#statsValueSecondary {
    color: #6e6e73;
    font-size: 13px;
    font-weight: 600;
    min-width: 24px;
}
QLabel#declarantNoteBanner {
    color: #5b21b6;
    background-color: #f5f3ff;
    border: 1px solid #e9d5ff;
    border-radius: 14px;
    padding: 10px 14px;
    font-size: 13px;
    font-weight: 500;
}
QFrame#rebillBlock {
    background-color: #ffffff;
    border: 1px solid #d2d2d7;
    border-radius: 18px;
    min-width: 260px;
    max-width: 320px;
}
QFrame#rebillBlockSelected {
    background-color: #ffffff;
    border: 2px solid #0071e3;
    border-radius: 18px;
    min-width: 260px;
    max-width: 320px;
}
QComboBox#paymentStatusPaid {
    background-color: #ecfdf3;
    color: #166534;
    border: 1px solid #bbf7d0;
    font-weight: 700;
    border-radius: 12px;
}
QComboBox#paymentStatusUnpaid {
    background-color: #fef2f2;
    color: #b91c1c;
    border: 1px solid #fecaca;
    font-weight: 700;
    border-radius: 12px;
}
QFrame#financeRowPaid {
    background-color: #ecfdf3;
    border: none;
    border-radius: 14px;
}
QFrame#financeRowUnpaid {
    background-color: #fef2f2;
    border: none;
    border-radius: 14px;
}
QFrame#myBaseCard {
    background-color: #ffffff;
    border: 1px solid #d2d2d7;
    border-radius: 20px;
    min-width: 720px;
    max-width: 900px;
}
QFrame#myBaseCardSelected {
    background-color: #ffffff;
    border: 2px solid #0071e3;
    border-radius: 20px;
    min-width: 720px;
    max-width: 900px;
}
QFrame#myBaseInnerBlock {
    background-color: #f5f5f7;
    border: 1px solid #e8e8ed;
    border-radius: 16px;
}
QLabel#myBaseBlockTitle {
    color: #1d1d1f;
    font-size: 13px;
    font-weight: 700;
    padding: 0;
    margin: 0;
}
QLabel#myBaseFieldCaption {
    color: #86868b;
    font-size: 11px;
    font-weight: 500;
}
QLabel#myBaseFieldValue {
    color: #1d1d1f;
    font-weight: 700;
}
QDoubleSpinBox#myBaseBktEdit {
    font-weight: 700;
    background: #ffffff;
    border: 1px solid #d2d2d7;
    border-radius: 10px;
    padding: 2px 4px;
    min-height: 22px;
}
QPushButton#updateIndicatorButton {
    background: #ffffff;
    border: 1px solid #d2d2d7;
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
    border-color: #d2d2d7;
    color: #86868b;
    background: #f5f5f7;
}
""" + _CALENDAR_QSS


_theme_mode = "default"


def current_theme_mode() -> str:
    return _theme_mode


def is_bento_ui() -> bool:
    return _theme_mode in ("bento", "bento_ult")


def is_bento_ui_ult() -> bool:
    return _theme_mode == "bento_ult"


def apply_app_theme(
    app: QApplication,
    *,
    bento_ui: bool = False,
    bento_ui_ult: bool = False,
) -> None:
    global _theme_mode
    if bento_ui_ult:
        from client.theme_bento_ult import BENTO_ULT_STYLESHEET

        _theme_mode = "bento_ult"
        sheet = BENTO_ULT_STYLESHEET
    elif bento_ui:
        _theme_mode = "bento"
        sheet = BENTO_STYLESHEET
    else:
        _theme_mode = "default"
        sheet = APP_STYLESHEET
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(sheet)


def set_bento_ui(enabled: bool) -> None:
    """Toggle base Bento skin (ignored while Ult is active)."""
    app = QApplication.instance()
    if app is None:
        return
    if is_bento_ui_ult():
        apply_app_theme(app, bento_ui=False, bento_ui_ult=True)
    else:
        apply_app_theme(app, bento_ui=enabled, bento_ui_ult=False)


def set_bento_ui_ult(enabled: bool, *, keep_bento: bool = False) -> None:
    app = QApplication.instance()
    if app is None:
        return
    if enabled:
        apply_app_theme(app, bento_ui=False, bento_ui_ult=True)
    else:
        apply_app_theme(app, bento_ui=keep_bento, bento_ui_ult=False)
