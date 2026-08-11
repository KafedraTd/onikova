from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import (
    QFileDialog,
    QHBoxLayout,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from client.api_client import ApiClient, ApiError
from client.widgets.section_view import SectionView
from shared.constants import (
    CONTRACT_FIELD_LABELS,
    COUNTERPARTY_FIELD_LABELS,
    EMPLOYEE_FIELD_LABELS,
    SERVICE_FIELD_LABELS,
    Section,
)


def _cols(labels: dict) -> list[tuple[str, str]]:
    return [(k, v) for k, v in labels.items()]


def _counterparty_label(row: dict) -> str:
    name = row.get("name") or ""
    inn = row.get("inn") or ""
    kpp = row.get("kpp") or ""
    extra = " / ".join(x for x in (inn, kpp) if x)
    return f"{name} ({extra})" if extra else name


COUNTERPARTY_LOOKUP = {
    "source": "counterparties",
    "display_key": "name",
    "id_key": "id",
    "label_fn": _counterparty_label,
}


def make_counterparties(api: ApiClient, perms: dict) -> SectionView:
    fields = [
        {"key": "name", "label": "Наименование", "type": "str"},
        {
            "type": "pair",
            "label": "ИНН/КПП",
            "keys": ["inn", "kpp"],
            "subtypes": ["str", "str"],
        },
        {"key": "contacts", "label": "Контакты", "type": "text"},
        {"key": "note", "label": "Примечание", "type": "text"},
    ]
    return SectionView(
        api,
        "/api/dictionaries/counterparties",
        "/api/dictionaries/counterparties/date-tree",
        _cols(COUNTERPARTY_FIELD_LABELS),
        fields,
        Section.COUNTERPARTIES.value,
        perms,
    )


def make_employees(api: ApiClient, perms: dict) -> SectionView:
    fields = [
        {"key": "full_name", "label": "ФИО", "type": "str"},
        {"key": "position", "label": "Должность", "type": "str"},
        {"key": "contacts", "label": "Контакты", "type": "text"},
        {"key": "note", "label": "Примечание", "type": "text"},
    ]
    return SectionView(
        api,
        "/api/dictionaries/employees",
        "/api/dictionaries/employees/date-tree",
        _cols(EMPLOYEE_FIELD_LABELS),
        fields,
        Section.EMPLOYEES.value,
        perms,
    )


def make_services(api: ApiClient, perms: dict) -> SectionView:
    fields = [
        {"key": "name", "label": "Наименование", "type": "str"},
        {"key": "price", "label": "Цена", "type": "decimal"},
        {"key": "note", "label": "Примечание", "type": "text"},
    ]
    return SectionView(
        api,
        "/api/dictionaries/services",
        "/api/dictionaries/services/date-tree",
        _cols(SERVICE_FIELD_LABELS),
        fields,
        Section.SERVICES.value,
        perms,
    )


def _contract_fields() -> list[dict]:
    customer_fill = {
        "customer": "name",
        "customer_inn": "inn",
        "customer_kpp": "kpp",
    }
    return [
        {
            "key": "executor",
            "label": "Исполнитель",
            "type": "lookup",
            **COUNTERPARTY_LOOKUP,
            "id_field": "executor_id",
            # исполнитель не автозаполняет другие поля
            "fill": {},
        },
        {
            "key": "customer",
            "label": "Заказчик",
            "type": "lookup",
            **COUNTERPARTY_LOOKUP,
            "id_field": "customer_id",
            "sync_id_field": "customer_id",
            "fill": customer_fill,
        },
        {
            "type": "pair",
            "label": "ИНН/КПП",
            "keys": ["customer_inn", "customer_kpp"],
            "subtypes": ["str", "str"],
            "lookups": {
                "customer_inn": {
                    **COUNTERPARTY_LOOKUP,
                    "display_key": "inn",
                    "id_field": "customer_id",
                    "sync_id_field": "customer_id",
                    "fill": customer_fill,
                    "label_fn": _counterparty_label,
                },
                "customer_kpp": {
                    **COUNTERPARTY_LOOKUP,
                    "display_key": "kpp",
                    "id_field": "customer_id",
                    "sync_id_field": "customer_id",
                    "fill": customer_fill,
                    "label_fn": _counterparty_label,
                },
            },
        },
        {
            "type": "pair",
            "label": "Номер и дата договора",
            "keys": ["contract_number", "contract_date"],
            "subtypes": ["str", "date"],
        },
        {
            "type": "pair",
            "label": "Ставка Осн.лист/Доп.тов",
            "keys": ["rate_dt", "rate_extra"],
            "subtypes": ["int", "int"],
        },
        {"key": "broker_processing", "label": "Брокерское оформл.", "type": "bool"},
        {"key": "dt_expenses", "label": "Расходы по ДТ", "type": "int"},
    ]


class ContractsView(QWidget):
    def __init__(self, api: ApiClient, perms: dict, parent=None):
        super().__init__(parent)
        self.api = api
        self.section = SectionView(
            api,
            "/api/dictionaries/contracts",
            "/api/dictionaries/contracts/date-tree",
            _cols(CONTRACT_FIELD_LABELS),
            _contract_fields(),
            Section.CONTRACTS.value,
            perms,
            lookup_sources={
                "counterparties": "/api/dictionaries/counterparties/options",
            },
        )
        self.btn_upload = QPushButton("Загрузить скан...")
        self.btn_download = QPushButton("Скачать скан...")
        self.btn_upload.clicked.connect(self._upload)
        self.btn_download.clicked.connect(self._download)
        bar = QHBoxLayout()
        bar.addWidget(self.btn_upload)
        bar.addWidget(self.btn_download)
        bar.addStretch()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addLayout(bar)
        layout.addWidget(self.section)

    def reload(self) -> None:
        self.section.reload()

    def set_show_date_tree(self, visible: bool) -> None:
        self.section.set_show_date_tree(visible)

    def _upload(self) -> None:
        item_id = self.section.detail.current_id() if self.section.detail else None
        if not item_id:
            QMessageBox.information(self, "Скан", "Сначала сохраните и выберите договор")
            return
        path, _ = QFileDialog.getOpenFileName(self, "Скан договора")
        if not path:
            return
        try:
            with open(path, "rb") as f:
                files = {"file": (Path(path).name, f, "application/octet-stream")}
                self.api.post(f"/api/dictionaries/contracts/{item_id}/scan", files=files)
            self.section.reload()
            QMessageBox.information(self, "Скан", "Файл загружен")
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)

    def _download(self) -> None:
        item_id = self.section.detail.current_id() if self.section.detail else None
        if not item_id:
            return
        try:
            headers = self.api._headers()
            resp = self.api._client.get(
                f"{self.api.base_url}/api/dictionaries/contracts/{item_id}/scan",
                headers=headers,
            )
            if resp.status_code >= 400:
                raise ApiError(resp.text, resp.status_code)
            name = "scan.bin"
            cd = resp.headers.get("content-disposition", "")
            if "filename=" in cd:
                name = cd.split("filename=")[-1].strip().strip('"')
            path, _ = QFileDialog.getSaveFileName(self, "Сохранить скан", name)
            if path:
                Path(path).write_bytes(resp.content)
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)
