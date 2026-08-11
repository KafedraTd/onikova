from __future__ import annotations

from typing import Any, Callable, Optional

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from client.api_client import ApiClient, ApiError
from client.widgets.bento_card import BentoCard
from client.widgets.data_table import DataTableWidget
from client.widgets.date_tree import DateTreeWidget
from client.widgets.detail_panel import DetailPanel
from client.widgets.stats_bar import StatsBar


class RecordFormDialog(QDialog):
    """Форма записи в отдельном окне (создать / двойной клик)."""

    def __init__(
        self,
        field_defs: list[dict],
        can_create: bool,
        can_update: bool,
        can_delete: bool,
        parent=None,
        *,
        lookup_loader: Optional[Callable[[str], list[dict]]] = None,
        defaults: Optional[dict] = None,
    ):
        super().__init__(parent)
        self.setWindowTitle("Запись")
        self.resize(520, 560)
        self._defaults = defaults or {}
        self.detail = DetailPanel()
        self.detail.set_fields(field_defs)
        if lookup_loader:
            self.detail.set_lookup_loader(lookup_loader)
        self.detail.set_permissions(can_create, can_update, can_delete)
        self._result_action: Optional[str] = None
        self._payload: Optional[dict] = None

        self.detail.save_clicked.connect(self._on_save)
        self.detail.delete_clicked.connect(self._on_delete)

        close_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        close_box.button(QDialogButtonBox.StandardButton.Close).setText("Закрыть")
        close_box.rejected.connect(self.reject)

        layout = QVBoxLayout(self)
        layout.addWidget(self.detail, 1)
        layout.addWidget(close_box)

    def open_new(self) -> tuple[Optional[str], Optional[dict], Optional[int]]:
        self.detail.clear_form()
        if self._defaults:
            self.detail.set_default_values(self._defaults)
        self.setWindowTitle("Новая запись")
        self._result_action = None
        self._payload = None
        self.exec()
        return self._result_action, self._payload, self.detail.current_id()

    def open_edit(self, row: dict) -> tuple[Optional[str], Optional[dict], Optional[int]]:
        self.detail.load_row(row)
        self.setWindowTitle(f"Запись #{row.get('id') or ''}")
        self._result_action = None
        self._payload = None
        self.exec()
        return self._result_action, self._payload, self.detail.current_id()

    def _on_save(self, data: dict) -> None:
        self._result_action = "save"
        self._payload = data
        self.accept()

    def _on_delete(self) -> None:
        self._result_action = "delete"
        self._payload = None
        self.accept()


def _default_stats(stats: StatsBar, rows: list[dict]) -> None:
    customers = {
        str(r.get("customer") or "").strip()
        for r in rows
        if str(r.get("customer") or "").strip()
    }
    goods = sum(int(r.get("goods_count") or 0) for r in rows)
    invoices = sum(1 for r in rows if str(r.get("invoice_number") or "").strip())
    total = 0
    for r in rows:
        try:
            total += int(float(r.get("total_rub") or 0))
        except (TypeError, ValueError):
            pass
    stats.update_stats(
        rows=len(rows),
        customers=len(customers),
        goods=goods,
        invoices=invoices,
        total=total,
    )


class SectionView(QWidget):
    """Reusable: date tree + table + (dialog form | inline detail) + optional stats."""

    def __init__(
        self,
        api: ApiClient,
        list_path: str,
        date_tree_path: str,
        columns: list,
        field_defs: list[dict],
        section_key: str,
        permissions: dict,
        create_path: Optional[str] = None,
        item_path_template: Optional[str] = None,
        transform_row: Optional[Callable[[dict], dict]] = None,
        parent=None,
        *,
        use_dialog_form: bool = False,
        stats_mode: Optional[str] = None,
        lookup_sources: Optional[dict[str, str]] = None,
        form_defaults: Optional[dict] = None,
        form_defaults_factory: Optional[Callable[[], dict]] = None,
    ):
        super().__init__(parent)
        self.api = api
        self.list_path = list_path
        self.date_tree_path = date_tree_path
        self.create_path = create_path or list_path
        self.item_path_template = item_path_template or (list_path.rstrip("/") + "/{id}")
        self.transform_row = transform_row or (lambda r: r)
        self.section_key = section_key
        self.permissions = permissions or {}
        self.field_defs = field_defs
        self.use_dialog_form = use_dialog_form
        self.stats_mode = stats_mode
        self.lookup_sources = lookup_sources or {}
        self.form_defaults = form_defaults or {}
        self.form_defaults_factory = form_defaults_factory
        self._year = self._month = self._day = None
        self.show_tree = True

        rule = self.permissions.get(section_key, {})
        self.can_create = bool(rule.get("can_create"))
        self.can_update = bool(rule.get("can_update"))
        self.can_delete = bool(rule.get("can_delete"))

        self.date_tree = DateTreeWidget()
        self.table = DataTableWidget(show_create=use_dialog_form and self.can_create)
        self.table.set_columns(columns)
        self.table.set_context_delete_enabled(self.can_delete)
        self.stats: Optional[StatsBar] = StatsBar() if (use_dialog_form or stats_mode) else None
        self.detail: Optional[DetailPanel] = None

        self.date_tree.filter_changed.connect(self._on_date_filter)
        self.table.filter_requested.connect(self.reload)
        self.table.sort_changed.connect(lambda *_: self.reload())
        self.table.delete_requested.connect(self._on_context_delete)
        if self.stats:
            self.table.visible_rows_changed.connect(lambda rows: _default_stats(self.stats, rows))

        table_stack = QWidget()
        stack_layout = QVBoxLayout(table_stack)
        stack_layout.setContentsMargins(0, 0, 0, 0)
        stack_layout.setSpacing(0)
        stack_layout.addWidget(self.table, 1)
        if self.stats:
            stack_layout.addWidget(self.stats)
        self._table_stack = table_stack

        if use_dialog_form:
            self.table.create_clicked.connect(self._open_create_dialog)
            self.table.row_double_clicked.connect(self._open_edit_dialog)
            right = table_stack
        else:
            self.detail = DetailPanel()
            self.detail.set_fields(field_defs)
            self.detail.set_lookup_loader(self._load_lookup)
            self.detail.set_permissions(self.can_create, self.can_update, self.can_delete)
            self.table.row_selected.connect(self.detail.load_row)
            self.table.row_double_clicked.connect(self.detail.load_row)
            self.detail.save_clicked.connect(self._on_save)
            self.detail.delete_clicked.connect(self._on_delete)
            self.detail.create_mode_requested.connect(self._apply_form_defaults)
            right = QSplitter(Qt.Orientation.Vertical)
            right.addWidget(table_stack)
            right.addWidget(self.detail)
            right.setStretchFactor(0, 3)
            right.setStretchFactor(1, 2)

        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.addWidget(self.date_tree)
        self.splitter.addWidget(right)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.date_tree.width_changed.connect(
            lambda w: self.splitter.setSizes([w, max(400, self.splitter.width() - w)])
        )

        self._right_pane = right
        self._ult_enabled = False
        self._ult_tree_card: Optional[BentoCard] = None
        self._ult_data_card: Optional[BentoCard] = None
        self._ult_stats_card: Optional[BentoCard] = None
        self._ult_host: Optional[QWidget] = None

        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(0, 0, 0, 0)
        self._root.setSpacing(0)
        self._root.addWidget(self.splitter)

    def set_bento_ult(self, enabled: bool) -> None:
        enabled = bool(enabled)
        if enabled == self._ult_enabled:
            return
        self._ult_enabled = enabled
        # detach current root child
        while self._root.count():
            item = self._root.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)

        if self._ult_tree_card:
            self._ult_tree_card.deleteLater()
            self._ult_tree_card = None
        if self._ult_data_card:
            self._ult_data_card.deleteLater()
            self._ult_data_card = None
        if self._ult_stats_card:
            self._ult_stats_card.deleteLater()
            self._ult_stats_card = None
        if self._ult_host:
            self._ult_host.deleteLater()
            self._ult_host = None

        if not enabled:
            # restore classic splitter composition
            if self.stats is not None and self.stats.parent() is not self._table_stack:
                self._table_stack.layout().addWidget(self.stats)
            if self.date_tree.parent() is not self.splitter:
                self.splitter.insertWidget(0, self.date_tree)
            if self._right_pane.parent() is not self.splitter:
                self.splitter.addWidget(self._right_pane)
            self.splitter.show()
            self._root.addWidget(self.splitter)
            return

        # Ult grid: tree card | data card ; stats card full width
        host = QWidget()
        host.setObjectName("bentoUltGrid")
        grid = QVBoxLayout(host)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(20)

        row = QHBoxLayout()
        row.setSpacing(20)
        self._ult_tree_card = BentoCard("Период", "today")
        self._ult_tree_card.set_body_widget(self.date_tree)
        self._ult_tree_card.setMinimumWidth(180)
        self._ult_tree_card.setMaximumWidth(280)

        # stats may be inside right pane; for ult pull stats into own card when present
        data_body = QWidget()
        data_lay = QVBoxLayout(data_body)
        data_lay.setContentsMargins(0, 0, 0, 0)
        data_lay.setSpacing(0)
        if self.stats is not None and self.stats.parent() is not None:
            # leave stats in place for non-dialog; for dialog form stats under table
            pass
        data_lay.addWidget(self._right_pane, 1)
        self._ult_data_card = BentoCard("Данные", "description", hoverable=False)
        self._ult_data_card.set_body_widget(data_body)

        row.addWidget(self._ult_tree_card, 0)
        row.addWidget(self._ult_data_card, 1)
        grid.addLayout(row, 1)

        if self.stats is not None:
            # move stats out from under table into own bento cell if currently under table_stack
            parent_lay = self.stats.parentWidget().layout() if self.stats.parentWidget() else None
            if parent_lay is not None:
                parent_lay.removeWidget(self.stats)
            self._ult_stats_card = BentoCard("Сводка", "money_bag", hoverable=True)
            self._ult_stats_card.set_body_widget(self.stats)
            self._ult_stats_card.setMaximumHeight(140)
            grid.addWidget(self._ult_stats_card, 0)

        self._ult_host = host
        self._root.addWidget(host)
        self.splitter.hide()

    def _load_lookup(self, source: str) -> list[dict]:
        path = self.lookup_sources.get(source)
        if not path:
            return []
        try:
            return self.api.get(path) or []
        except ApiError:
            return []

    def _current_defaults(self) -> dict:
        data = dict(self.form_defaults)
        if self.form_defaults_factory:
            data.update(self.form_defaults_factory() or {})
        return data

    def _apply_form_defaults(self) -> None:
        if self.detail:
            self.detail.set_default_values(self._current_defaults())

    def set_show_date_tree(self, visible: bool) -> None:
        self.show_tree = visible
        self.date_tree.setVisible(visible)

    def set_visible_columns(self, keys: list[str], all_columns: list[tuple[str, str]]) -> None:
        cols = [c for c in all_columns if c[0] in keys] or all_columns
        self.table.set_columns(cols)

    def _on_date_filter(self, year, month, day) -> None:
        self._year, self._month, self._day = year, month, day
        self.reload(refresh_tree=False)

    def reload(self, *, refresh_tree: bool = True) -> None:
        try:
            if self.show_tree and refresh_tree:
                tree = self.api.get(self.date_tree_path) or []
                self.date_tree.load_tree(tree)
            rows = self.api.list_with_filters(
                self.list_path,
                q=self.table.get_text_filter(),
                sort_by=self.table.sort_key,
                sort_dir=self.table.sort_dir,
                year=self._year,
                month=self._month,
                day=self._day,
                column_filters=self.table.get_column_filters(),
            )
            rows = [self.transform_row(r) for r in rows]
            self.table.set_rows(rows)
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)

    def _open_create_dialog(self) -> None:
        dlg = RecordFormDialog(
            self.field_defs,
            self.can_create,
            self.can_update,
            self.can_delete,
            self,
            lookup_loader=self._load_lookup,
            defaults=self._current_defaults(),
        )
        action, payload, item_id = dlg.open_new()
        if action == "save" and payload is not None:
            self._persist_save(None, payload)

    def _open_edit_dialog(self, row: dict) -> None:
        dlg = RecordFormDialog(
            self.field_defs,
            self.can_create,
            self.can_update,
            self.can_delete,
            self,
            lookup_loader=self._load_lookup,
            defaults=self._current_defaults(),
        )
        action, payload, item_id = dlg.open_edit(row)
        if action == "save" and payload is not None:
            self._persist_save(item_id, payload)
        elif action == "delete":
            self._persist_delete(item_id)

    def _on_context_delete(self, row: dict) -> None:
        if not self.can_delete:
            return
        item_id = row.get("id")
        if item_id is None:
            return
        reply = QMessageBox.question(
            self,
            "Подтверждение",
            "Удалить выбранную запись?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        self._persist_delete(int(item_id))

    def _persist_save(self, item_id: Optional[int], data: dict) -> None:
        try:
            if item_id is None:
                self.api.post(self.create_path, json_body=data)
            else:
                path = self.item_path_template.format(id=item_id)
                self.api.put(path, json_body=data)
            self.reload()
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)

    def _persist_delete(self, item_id: Optional[int]) -> None:
        if item_id is None:
            return
        try:
            path = self.item_path_template.format(id=item_id)
            self.api.delete(path)
            if self.detail:
                self.detail.clear_form()
            self.reload()
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)

    def _on_save(self, data: dict) -> None:
        if not self.detail:
            return
        self._persist_save(self.detail.current_id(), data)

    def _on_delete(self) -> None:
        if not self.detail:
            return
        self._persist_delete(self.detail.current_id())
        self.detail.clear_form()


class StubSection(QWidget):
    def __init__(self, title: str, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        label = QLabel(f"{title}\n\nРаздел в разработке")
        label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        label.setStyleSheet("color: #666; font-size: 16px;")
        layout.addWidget(label)
