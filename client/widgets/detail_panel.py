from __future__ import annotations

from datetime import date, datetime
from typing import Any, Callable, Optional

from time import monotonic_ns

from PySide6.QtCore import QDate, Qt, Signal, QEvent
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QCalendarWidget,
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from client.widgets.lookup_edit import LookupLineEdit


class DateEditFlexible(QWidget):
    """Поле даты: свободный ввод дд.мм.гггг + кнопка ▼ с календарём (как у lookup)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._empty = True
        self._hide_tick_ms = 0

        self.date_edit = QDateEdit()
        self.date_edit.setCalendarPopup(False)
        self.date_edit.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        self.date_edit.setDisplayFormat("dd.MM.yyyy")
        self.date_edit.setSpecialValueText("")
        self.date_edit.setKeyboardTracking(True)
        self.date_edit.setMinimumDate(QDate(1900, 1, 1))
        self.date_edit.setMaximumDate(QDate(2100, 12, 31))
        self.date_edit.setDate(QDate.currentDate())
        self.date_edit.lineEdit().setPlaceholderText("дд.мм.гггг")
        self.date_edit.lineEdit().textChanged.connect(self._on_text_changed)

        self.btn = QToolButton()
        self.btn.setText("▼")
        self.btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.btn.setFixedWidth(28)
        self.btn.clicked.connect(self._toggle_calendar)

        self.popup = QFrame()
        self.popup.setObjectName("datePopup")
        self.popup.setFrameShape(QFrame.Shape.StyledPanel)
        self.popup.setWindowFlags(
            Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint
        )
        self.calendar = QCalendarWidget()
        self.calendar.setGridVisible(True)
        self.calendar.setVerticalHeaderFormat(QCalendarWidget.VerticalHeaderFormat.NoVerticalHeader)
        self.calendar.clicked.connect(self._on_calendar_clicked)
        pl = QVBoxLayout(self.popup)
        pl.setContentsMargins(4, 4, 4, 4)
        pl.addWidget(self.calendar)
        self.popup.installEventFilter(self)

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(0)
        row.addWidget(self.date_edit, 1)
        row.addWidget(self.btn)

    def eventFilter(self, obj, event) -> bool:
        try:
            if obj is self.popup and event.type() == QEvent.Type.Hide:
                self._hide_tick_ms = monotonic_ns() // 1_000_000
        except RuntimeError:
            return False
        return super().eventFilter(obj, event)

    def _on_text_changed(self, text: str) -> None:
        self._empty = not text.strip()

    def _toggle_calendar(self) -> None:
        now_ms = monotonic_ns() // 1_000_000
        if self.popup.isVisible():
            self.popup.hide()
            self._hide_tick_ms = now_ms
            return
        if now_ms - self._hide_tick_ms < 280:
            return
        self._place_and_show()

    def _place_and_show(self) -> None:
        if not self._empty and self.date_edit.date().isValid():
            self.calendar.setSelectedDate(self.date_edit.date())
        else:
            self.calendar.setSelectedDate(QDate.currentDate())
        g = self.mapToGlobal(self.rect().bottomLeft())
        self.popup.adjustSize()
        self.popup.move(g)
        self.popup.show()

    def _on_calendar_clicked(self, qd: QDate) -> None:
        self.date_edit.setDate(qd)
        self._empty = False
        self.popup.hide()
        self._hide_tick_ms = monotonic_ns() // 1_000_000
        self.date_edit.setFocus(Qt.FocusReason.OtherFocusReason)

    def set_date(self, value: Any) -> None:
        if not value:
            self._empty = True
            self.date_edit.lineEdit().clear()
            return
        if isinstance(value, str):
            if "T" in value:
                value = value[:10]
            for fmt in ("%Y-%m-%d", "%d.%m.%Y"):
                try:
                    d = datetime.strptime(value, fmt).date()
                    self.date_edit.setDate(QDate(d.year, d.month, d.day))
                    self._empty = False
                    return
                except ValueError:
                    continue
            self.date_edit.lineEdit().setText(value)
            self._empty = not value.strip()
            return
        if isinstance(value, datetime):
            value = value.date()
        if isinstance(value, date):
            self.date_edit.setDate(QDate(value.year, value.month, value.day))
            self._empty = False

    def get_iso(self) -> Optional[str]:
        text = self.date_edit.lineEdit().text().strip()
        if not text:
            return None
        qd = QDate.fromString(text, "dd.MM.yyyy")
        if qd.isValid():
            return qd.toString("yyyy-MM-dd")
        if self.date_edit.date().isValid() and not self._empty:
            return self.date_edit.date().toString("yyyy-MM-dd")
        return None


def _make_simple_widget(ftype: str, field: dict) -> QWidget:
    if ftype == "bool":
        return QCheckBox()
    if ftype == "int":
        w = QSpinBox()
        w.setMaximum(10**9)
        w.setMinimum(-10**9)
        w.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        return w
    if ftype == "decimal":
        w = QDoubleSpinBox()
        w.setDecimals(2)
        w.setMaximum(10**12)
        w.setMinimum(-10**12)
        w.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
        return w
    if ftype == "date":
        return DateEditFlexible()
    if ftype == "text":
        w = QTextEdit()
        w.setMaximumHeight(80)
        return w
    if ftype == "combo":
        w = QComboBox()
        w.setEditable(False)
        w.addItems(field.get("options") or [])
        return w
    if ftype == "label":
        return QLabel("")
    return QLineEdit()


class DetailPanel(QWidget):
    save_clicked = Signal(dict)
    delete_clicked = Signal()
    create_mode_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.field_defs: list[dict] = []
        self.widgets: dict[str, QWidget] = {}
        self._id_values: dict[str, Optional[int]] = {}
        self._current_id: Optional[int] = None
        self._read_only = False
        self._lookup_loader: Optional[Callable[[str], list[dict]]] = None
        self._options_cache: dict[str, list[dict]] = {}

        self.title = QLabel("Запись")
        self.form = QFormLayout()
        self.form_host = QWidget()
        self.form_host.setLayout(self.form)

        self.btn_new = QPushButton("Создать")
        self.btn_new.setObjectName("primaryButton")
        self.btn_edit_save = QPushButton("Сохранить")
        self.btn_delete = QPushButton("Удалить")
        self.btn_delete.setObjectName("dangerButton")
        self.btn_new.clicked.connect(self._on_new)
        self.btn_edit_save.clicked.connect(self._on_save)
        self.btn_delete.clicked.connect(self._on_delete)

        buttons = QHBoxLayout()
        buttons.addWidget(self.btn_new)
        buttons.addWidget(self.btn_edit_save)
        buttons.addWidget(self.btn_delete)
        buttons.addStretch()

        layout = QVBoxLayout(self)
        layout.addWidget(self.title)
        layout.addWidget(self.form_host)
        layout.addLayout(buttons)
        layout.addStretch()

    def set_lookup_loader(self, loader: Callable[[str], list[dict]]) -> None:
        """loader(source_name) -> list of option dicts."""
        self._lookup_loader = loader
        self._options_cache.clear()
        self._refresh_lookups()

    def set_permissions(self, can_create: bool, can_update: bool, can_delete: bool) -> None:
        self.btn_new.setVisible(can_create)
        self.btn_edit_save.setVisible(can_update)
        self.btn_delete.setVisible(can_delete)
        self._read_only = not can_update

    def set_fields(self, fields: list[dict]) -> None:
        while self.form.rowCount():
            self.form.removeRow(0)
        self.widgets.clear()
        self._id_values.clear()
        self.field_defs = fields
        for f in fields:
            ftype = f.get("type", "str")
            if ftype == "pair":
                self._add_pair_row(f)
                continue
            key = f["key"]
            if ftype == "lookup":
                w = LookupLineEdit(
                    display_key=f.get("display_key", "name"),
                    id_key=f.get("id_key", "id"),
                    label_fn=f.get("label_fn"),
                    placeholder=f.get("placeholder") or "",
                )
                id_field = f.get("id_field")
                if id_field:
                    self._id_values[id_field] = None
                w.item_chosen.connect(lambda row, ff=f: self._on_lookup_chosen(ff, row))
                self.widgets[key] = w
            else:
                w = _make_simple_widget(ftype, f)
                self.widgets[key] = w
            self.form.addRow(f["label"] + ":", w)
        self._refresh_lookups()

    def _add_pair_row(self, field: dict) -> None:
        keys = field["keys"]
        subtypes = field.get("subtypes") or ["str", "str"]
        host = QWidget()
        row = QHBoxLayout(host)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        for key, subtype in zip(keys, subtypes):
            # find nested lookup meta on field.lookups
            lookups = field.get("lookups") or {}
            if key in lookups:
                meta = lookups[key]
                w = LookupLineEdit(
                    display_key=meta.get("display_key", "name"),
                    id_key=meta.get("id_key", "id"),
                    label_fn=meta.get("label_fn"),
                )
                id_field = meta.get("id_field")
                if id_field:
                    self._id_values[id_field] = None
                w.item_chosen.connect(lambda r, m=meta, k=key: self._on_lookup_chosen({**m, "key": k}, r))
            else:
                w = _make_simple_widget(subtype, {"key": key, "type": subtype, "options": field.get("options")})
            self.widgets[key] = w
            row.addWidget(w, 1)
        self.form.addRow(field["label"] + ":", host)

    def _options_for(self, source: str) -> list[dict]:
        if source in self._options_cache:
            return self._options_cache[source]
        if not self._lookup_loader:
            return []
        try:
            rows = self._lookup_loader(source) or []
        except Exception:
            rows = []
        self._options_cache[source] = rows
        return rows

    def _refresh_lookups(self) -> None:
        for f in self.field_defs:
            if f.get("type") == "lookup":
                w = self.widgets.get(f["key"])
                if isinstance(w, LookupLineEdit):
                    w.set_options(self._options_for(f.get("source", "")))
            if f.get("type") == "pair":
                for key, meta in (f.get("lookups") or {}).items():
                    w = self.widgets.get(key)
                    if isinstance(w, LookupLineEdit):
                        w.set_options(self._options_for(meta.get("source", "")))

    def _on_lookup_chosen(self, field: dict, row: dict) -> None:
        id_field = field.get("id_field")
        sync = field.get("sync_id_field")
        chosen_id = row.get("id")
        if id_field:
            self._id_values[id_field] = chosen_id
        if sync:
            self._id_values[sync] = chosen_id
        for target_key, src_key in (field.get("fill") or {}).items():
            w = self.widgets.get(target_key)
            if w is None:
                continue
            value = "" if row.get(src_key) is None else str(row.get(src_key))
            if isinstance(w, LookupLineEdit):
                w.set_selected_id(chosen_id if (sync or id_field) else None, value)
            elif isinstance(w, QLineEdit):
                w.setText(value)
            elif isinstance(w, QLabel):
                w.setText(value)
        key = field.get("key")
        primary = self.widgets.get(key)
        if isinstance(primary, LookupLineEdit):
            dk = field.get("display_key", "name")
            primary.set_selected_id(chosen_id, "" if row.get(dk) is None else str(row.get(dk)))

    def clear_form(self) -> None:
        self._current_id = None
        self.title.setText("Новая запись")
        for key in list(self._id_values.keys()):
            self._id_values[key] = None
        for f in self.field_defs:
            if f.get("type") == "pair":
                for key, subtype in zip(f["keys"], f.get("subtypes") or ["str", "str"]):
                    self._clear_widget(key, subtype if key not in (f.get("lookups") or {}) else "lookup")
                continue
            self._clear_widget(f["key"], f.get("type", "str"))

    def _clear_widget(self, key: str, ftype: str) -> None:
        w = self.widgets.get(key)
        if w is None:
            return
        if ftype == "bool":
            w.setChecked(False)
        elif ftype == "int":
            w.setValue(0)
        elif ftype == "decimal":
            w.setValue(0.0)
        elif ftype == "date":
            w.set_date(None)
        elif ftype == "text":
            w.clear()
        elif ftype == "combo":
            w.setCurrentIndex(0)
        elif ftype == "label":
            w.setText("")
        elif ftype == "lookup" or isinstance(w, LookupLineEdit):
            w.clear()
        else:
            w.clear()

    def load_row(self, row: dict) -> None:
        self._current_id = row.get("id")
        self.title.setText(f"Запись #{self._current_id}" if self._current_id else "Запись")
        for id_field in list(self._id_values.keys()):
            val = row.get(id_field)
            self._id_values[id_field] = int(val) if val is not None else None

        flat_fields: list[tuple[str, str]] = []
        for f in self.field_defs:
            if f.get("type") == "pair":
                for key, subtype in zip(f["keys"], f.get("subtypes") or ["str", "str"]):
                    if key in (f.get("lookups") or {}):
                        flat_fields.append((key, "lookup"))
                    else:
                        flat_fields.append((key, subtype))
            else:
                flat_fields.append((f["key"], f.get("type", "str")))

        for key, ftype in flat_fields:
            if key not in self.widgets:
                continue
            w = self.widgets[key]
            value = row.get(key)
            if ftype == "lookup" or isinstance(w, LookupLineEdit):
                # find id_field from defs
                id_field = None
                for f in self.field_defs:
                    if f.get("type") == "lookup" and f.get("key") == key:
                        id_field = f.get("id_field")
                    if f.get("type") == "pair":
                        meta = (f.get("lookups") or {}).get(key)
                        if meta:
                            id_field = meta.get("id_field")
                sid = row.get(id_field) if id_field else None
                w.set_selected_id(sid, "" if value is None else str(value))
            elif ftype == "bool":
                w.setChecked(bool(value))
            elif ftype == "int":
                w.setValue(int(value or 0))
            elif ftype == "decimal":
                w.setValue(float(value or 0))
            elif ftype == "date":
                w.set_date(value)
            elif ftype == "text":
                w.setPlainText("" if value is None else str(value))
            elif ftype == "combo":
                idx = w.findText(str(value) if value is not None else "")
                w.setCurrentIndex(max(0, idx))
            elif ftype == "label":
                w.setText("" if value is None else str(value))
            else:
                w.setText("" if value is None else str(value))

    def collect(self) -> dict:
        data: dict[str, Any] = {}
        for id_field, val in self._id_values.items():
            data[id_field] = val

        def collect_one(key: str, ftype: str, readonly: bool = False) -> None:
            if readonly or ftype == "label":
                return
            w = self.widgets[key]
            if ftype == "bool":
                data[key] = w.isChecked()
            elif ftype == "int":
                data[key] = w.value()
            elif ftype == "decimal":
                data[key] = round(w.value(), 2)
            elif ftype == "date":
                data[key] = w.get_iso()
            elif ftype == "text":
                data[key] = w.toPlainText()
            elif ftype == "combo":
                data[key] = w.currentText()
            elif ftype == "lookup" or isinstance(w, LookupLineEdit):
                data[key] = w.text()
                # id already in _id_values
            else:
                data[key] = w.text()

        for f in self.field_defs:
            if f.get("type") == "pair":
                for key, subtype in zip(f["keys"], f.get("subtypes") or ["str", "str"]):
                    ftype = "lookup" if key in (f.get("lookups") or {}) else subtype
                    collect_one(key, ftype, f.get("readonly", False))
            else:
                collect_one(f["key"], f.get("type", "str"), f.get("readonly", False))
        return data

    def current_id(self) -> Optional[int]:
        return self._current_id

    def set_default_values(self, values: dict) -> None:
        """Apply defaults after clear (e.g. current user FIO)."""
        for key, value in values.items():
            if key in self._id_values and key.endswith("_id"):
                self._id_values[key] = value
                continue
            w = self.widgets.get(key)
            if w is None:
                continue
            if isinstance(w, LookupLineEdit):
                w.set_selected_id(values.get(f"{key}_id") or values.get("declarant_user_id"), str(value or ""))
            elif isinstance(w, QLineEdit):
                w.setText(str(value or ""))
            elif isinstance(w, QComboBox):
                idx = w.findText(str(value or ""))
                if idx >= 0:
                    w.setCurrentIndex(idx)

    def _on_new(self) -> None:
        self.clear_form()
        self.create_mode_requested.emit()

    def _on_save(self) -> None:
        if self._read_only:
            return
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            "Сохранить изменения в записи?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.save_clicked.emit(self.collect())

    def _on_delete(self) -> None:
        if self._current_id is None:
            return
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            "Удалить выбранную запись?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self.delete_clicked.emit()
