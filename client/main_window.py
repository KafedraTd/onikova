from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHBoxLayout,
    QMainWindow,
    QMessageBox,
    QStackedWidget,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from client.api_client import ApiClient, ApiError
from client.config import clear_token
from client.theme import set_bento_ui, set_bento_ui_ult
from client.views.admin import ColumnsDialog, PermissionsAdminView, UsersAdminView
from client.views.cost import CostView
from client.views.dictionaries import ContractsView, make_counterparties, make_employees, make_services
from client.widgets.bento_card import BentoCard
from client.widgets.collapsible_sidebar import CollapsibleSidebar
from client.widgets.section_view import StubSection
from client.widgets.update_indicator import UpdateIndicatorButton
from shared.constants import (
    CONTRACT_FIELD_LABELS,
    COUNTERPARTY_FIELD_LABELS,
    EMPLOYEE_FIELD_LABELS,
    Role,
    SECTION_LABELS,
    SERVICE_FIELD_LABELS,
    Section,
)
from shared.version import APP_VERSION

NAV_ICONS = {
    Section.COST.value: "description",
    Section.EXPENSES.value: "account_balance_wallet",
    Section.SALARY.value: "credit_card_heart",
    Section.VACATIONS.value: "beach_access",
    Section.PROFIT.value: "money_bag",
    "contracts": "book",
    "counterparties": "person",
    "employees": "person",
    "services": "book",
    "users": "person",
    "permissions": "shield",
}

DICT_TITLES = {
    "contracts": "Договоры",
    "counterparties": "Контрагенты",
    "employees": "Сотрудники",
    "services": "Услуги",
}


class MainWindow(QMainWindow):
    def __init__(self, api: ApiClient, user: dict):
        super().__init__()
        self.api = api
        self.user = user
        self.perms = user.get("permissions") or {}
        self.setWindowTitle(f"KSY Manager — {user.get('full_name')} ({user.get('role')}) · v{APP_VERSION}")
        self.resize(1280, 800)

        self.stack = QStackedWidget()
        self.nav = CollapsibleSidebar()
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)

        self.pages: dict[str, QWidget] = {}
        self._build_pages()
        self._build_menu()

        self._right = QVBoxLayout()
        self._right.setContentsMargins(8, 12, 12, 12)
        self._right.addWidget(self.stack)
        self.right_w = QWidget()
        self.right_w.setLayout(self._right)

        self.body = QHBoxLayout()
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(0)
        self.body.addWidget(self.nav)
        self.body.addWidget(self.right_w, 1)
        self.central = QWidget()
        self.central.setLayout(self.body)
        self.setCentralWidget(self.central)

        self._nav_card: BentoCard | None = None
        self._content_card: BentoCard | None = None
        self._ult_layout = False

        self.setStatusBar(QStatusBar())
        self.statusBar().showMessage(f"{user.get('full_name')} · {user.get('role')}")

        self._view_settings = {
            "show_date_tree": True,
            "hidden_columns": {},
            "my_base_card_view": False,
            "bento_ui": False,
            "bento_ui_ult": False,
        }
        self._load_view_settings()
        self._reload_current()

    def _add_page(
        self,
        key: str,
        title: str,
        widget: QWidget,
        *,
        secondary: bool = False,
        icon_name: str | None = None,
    ) -> None:
        self.pages[key] = widget
        self.nav.add_item(
            title,
            icon_name or NAV_ICONS.get(key, "folder"),
            secondary=secondary,
        )
        self.stack.addWidget(widget)

    def _build_pages(self) -> None:
        if self.perms.get(Section.COST.value, {}).get("can_access", True):
            self.cost_view = CostView(self.api, self.user, self.perms)
            self._add_page(Section.COST.value, SECTION_LABELS[Section.COST], self.cost_view)
        for section in (Section.EXPENSES, Section.SALARY, Section.VACATIONS, Section.PROFIT):
            if self.perms.get(section.value, {}).get("can_access", True):
                self._add_page(section.value, SECTION_LABELS[section], StubSection(SECTION_LABELS[section]))

        self.contracts_view = ContractsView(self.api, self.perms)
        self.counterparties_view = make_counterparties(self.api, self.perms)
        self.employees_view = make_employees(self.api, self.perms)
        self.services_view = make_services(self.api, self.perms)

        if self.user.get("role") == Role.DIRECTOR.value:
            self.users_view = UsersAdminView(self.api)
            self.permissions_view = PermissionsAdminView(self.api)
            self._add_page("users", "Пользователи", self.users_view, secondary=True)
            self._add_page("permissions", "Права", self.permissions_view, secondary=True)

    def _build_menu(self) -> None:
        menu = self.menuBar()
        dicts = menu.addMenu("Справочники")
        dicts.addAction("Договоры", lambda: self._open_dict("contracts"))
        dicts.addAction("Контрагенты", lambda: self._open_dict("counterparties"))
        dicts.addAction("Сотрудники", lambda: self._open_dict("employees"))
        dicts.addAction("Услуги", lambda: self._open_dict("services"))

        view = menu.addMenu("Вид")
        self.act_toggle_tree = view.addAction("Показать/скрыть дерево дат")
        self.act_toggle_tree.triggered.connect(self._toggle_tree)
        view.addAction("Колонки таблицы...", self._configure_columns)
        if self.user.get("role") == Role.DIRECTOR.value:
            self.act_card_view = view.addAction("Моя база: режим карточек")
            self.act_card_view.setCheckable(True)
            self.act_card_view.triggered.connect(self._toggle_my_base_card_view)
        self.act_bento_ui = view.addAction("Тема: Bento UI")
        self.act_bento_ui.setCheckable(True)
        self.act_bento_ui.triggered.connect(self._toggle_bento_ui)
        self.act_bento_ult = view.addAction("Тема: Bento UI Ult.")
        self.act_bento_ult.setCheckable(True)
        self.act_bento_ult.triggered.connect(self._toggle_bento_ult)

        if self.user.get("role") == Role.DIRECTOR.value:
            admin = menu.addMenu("Администрирование")
            admin.addAction("Пользователи", lambda: self._focus_page("users"))
            admin.addAction("Права", lambda: self._focus_page("permissions"))

        account = menu.addMenu("Аккаунт")
        account.addAction("Выход", self._logout)

        self.update_btn = UpdateIndicatorButton()
        menu.setCornerWidget(self.update_btn, Qt.Corner.TopRightCorner)
        self.update_btn.check_now()

    def _open_dict(self, name: str) -> None:
        mapping = {
            "contracts": self.contracts_view,
            "counterparties": self.counterparties_view,
            "employees": self.employees_view,
            "services": self.services_view,
        }
        widget = mapping[name]
        if widget not in [self.stack.widget(i) for i in range(self.stack.count())]:
            self._add_page(name, DICT_TITLES[name], widget, secondary=True)
            if self._ult_layout:
                target = widget.section if hasattr(widget, "section") else widget
                if hasattr(target, "set_bento_ult"):
                    target.set_bento_ult(True)
        for i in range(self.stack.count()):
            if self.stack.widget(i) is widget:
                self.nav.setCurrentRow(i)
                if hasattr(widget, "reload"):
                    widget.reload()
                elif hasattr(widget, "section"):
                    widget.section.reload()
                break

    def _focus_page(self, key: str) -> None:
        keys = list(self.pages.keys())
        if key in keys:
            idx = keys.index(key)
            self.nav.setCurrentRow(idx)
            w = self.pages[key]
            if hasattr(w, "reload"):
                w.reload()

    def _load_view_settings(self) -> None:
        try:
            self._view_settings = self.api.get("/api/permissions/view") or self._view_settings
            show = bool(self._view_settings.get("show_date_tree", True))
            self._apply_tree_visibility(show)
            card = bool(self._view_settings.get("my_base_card_view", False))
            self._apply_my_base_card_view(card)
            if hasattr(self, "act_card_view"):
                self.act_card_view.setChecked(card)
            bento = bool(self._view_settings.get("bento_ui", False))
            ult = bool(self._view_settings.get("bento_ui_ult", False))
            self.act_bento_ui.setChecked(bento and not ult)
            self.act_bento_ult.setChecked(ult)
            self._apply_theme_flags(bento=bento, ult=ult)
        except ApiError:
            pass

    def _apply_theme_flags(self, *, bento: bool, ult: bool) -> None:
        if ult:
            set_bento_ui_ult(True)
        else:
            set_bento_ui_ult(False, keep_bento=bento)
        self._apply_bento_ult_layout(ult)
        self._apply_bento_ult_pages(ult)

    def _apply_tree_visibility(self, show: bool) -> None:
        for w in self.pages.values():
            if hasattr(w, "set_show_date_tree"):
                w.set_show_date_tree(show)
            if hasattr(w, "section") and hasattr(w.section, "set_show_date_tree"):
                w.section.set_show_date_tree(show)
        for w in (self.contracts_view, self.counterparties_view, self.employees_view, self.services_view):
            if hasattr(w, "set_show_date_tree"):
                w.set_show_date_tree(show)
            if hasattr(w, "section"):
                w.section.set_show_date_tree(show)

    def _toggle_tree(self) -> None:
        show = not bool(self._view_settings.get("show_date_tree", True))
        self._view_settings["show_date_tree"] = show
        self._apply_tree_visibility(show)
        try:
            self.api.put("/api/permissions/view", json_body={"show_date_tree": show})
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)

    def _apply_my_base_card_view(self, enabled: bool) -> None:
        if hasattr(self, "cost_view") and hasattr(self.cost_view, "set_my_base_card_view"):
            self.cost_view.set_my_base_card_view(enabled)

    def _toggle_my_base_card_view(self) -> None:
        enabled = bool(self.act_card_view.isChecked())
        self._view_settings["my_base_card_view"] = enabled
        self._apply_my_base_card_view(enabled)
        try:
            self.api.put("/api/permissions/view", json_body={"my_base_card_view": enabled})
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)

    def _apply_bento_ui(self, enabled: bool) -> None:
        if self.act_bento_ult.isChecked():
            return
        set_bento_ui(bool(enabled))

    def _toggle_bento_ui(self) -> None:
        enabled = bool(self.act_bento_ui.isChecked())
        if enabled and self.act_bento_ult.isChecked():
            self.act_bento_ult.setChecked(False)
            self._view_settings["bento_ui_ult"] = False
            self._apply_bento_ult_layout(False)
            self._apply_bento_ult_pages(False)
        self._view_settings["bento_ui"] = enabled
        self._apply_bento_ui(enabled)
        try:
            self.api.put(
                "/api/permissions/view",
                json_body={"bento_ui": enabled, "bento_ui_ult": False} if enabled else {"bento_ui": enabled},
            )
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)

    def _toggle_bento_ult(self) -> None:
        enabled = bool(self.act_bento_ult.isChecked())
        self._view_settings["bento_ui_ult"] = enabled
        if enabled:
            self.act_bento_ui.setChecked(False)
        keep_bento = bool(self._view_settings.get("bento_ui", False)) and not enabled
        set_bento_ui_ult(enabled, keep_bento=keep_bento)
        self._apply_bento_ult_layout(enabled)
        self._apply_bento_ult_pages(enabled)
        try:
            self.api.put("/api/permissions/view", json_body={"bento_ui_ult": enabled})
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)
        if enabled:
            QMessageBox.information(
                self,
                "Bento UI Ult.",
                "Режим Ult. включён. При неполной перестройке отдельных экранов "
                "перезапустите программу — настройка уже сохранена.",
            )

    def _apply_bento_ult_layout(self, enabled: bool) -> None:
        if enabled == self._ult_layout:
            return
        self._ult_layout = enabled

        # Detach known children from body
        while self.body.count():
            item = self.body.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)

        if self._nav_card is not None:
            self._nav_card.deleteLater()
            self._nav_card = None
        if self._content_card is not None:
            self._content_card.deleteLater()
            self._content_card = None

        if enabled:
            self.central.setObjectName("bentoUltRoot")
            self.body.setContentsMargins(20, 20, 20, 20)
            self.body.setSpacing(20)
            self.nav.title.hide()
            self._nav_card = BentoCard("Разделы", "menu", hoverable=True)
            self._nav_card.set_body_widget(self.nav)
            self._sync_nav_card_width()
            try:
                self.nav.toggle_btn.clicked.disconnect(self._sync_nav_card_width)
            except (RuntimeError, TypeError):
                pass
            self.nav.toggle_btn.clicked.connect(self._sync_nav_card_width)
            self._content_card = BentoCard("Рабочая область", "folder_open", hoverable=False)
            self._right.setContentsMargins(0, 0, 0, 0)
            self._content_card.set_body_widget(self.right_w)
            self.body.addWidget(self._nav_card, 0)
            self.body.addWidget(self._content_card, 1)
        else:
            try:
                self.nav.toggle_btn.clicked.disconnect(self._sync_nav_card_width)
            except (RuntimeError, TypeError):
                pass
            self.central.setObjectName("")
            self.body.setContentsMargins(0, 0, 0, 0)
            self.body.setSpacing(0)
            self.nav.title.show()
            self._right.setContentsMargins(8, 12, 12, 12)
            self.body.addWidget(self.nav)
            self.body.addWidget(self.right_w, 1)
        self.central.style().unpolish(self.central)
        self.central.style().polish(self.central)

    def _sync_nav_card_width(self) -> None:
        if self._nav_card is None:
            return
        # sidebar EXPANDED_W/COLLAPSED_W + card chrome
        w = self.nav.width() + 48
        self._nav_card.setFixedWidth(max(96, w))

    def _apply_bento_ult_pages(self, enabled: bool) -> None:
        if hasattr(self, "cost_view") and hasattr(self.cost_view, "set_bento_ult"):
            self.cost_view.set_bento_ult(enabled)
        for w in (self.contracts_view, self.counterparties_view, self.employees_view, self.services_view):
            target = w.section if hasattr(w, "section") else w
            if hasattr(target, "set_bento_ult"):
                target.set_bento_ult(enabled)
        for w in self.pages.values():
            if hasattr(w, "set_bento_ult"):
                w.set_bento_ult(enabled)

    def _configure_columns(self) -> None:
        current = self.stack.currentWidget()
        section = Section.COST.value
        labels = {}
        if current is self.contracts_view:
            section = Section.CONTRACTS.value
            labels = CONTRACT_FIELD_LABELS
        elif current is self.counterparties_view:
            section = Section.COUNTERPARTIES.value
            labels = COUNTERPARTY_FIELD_LABELS
        elif current is self.employees_view:
            section = Section.EMPLOYEES.value
            labels = EMPLOYEE_FIELD_LABELS
        elif current is self.services_view:
            section = Section.SERVICES.value
            labels = SERVICE_FIELD_LABELS
        else:
            from shared.constants import DECLARANT_COST_FIELD_LABELS

            labels = DECLARANT_COST_FIELD_LABELS

        hidden = (self._view_settings.get("hidden_columns") or {}).get(section, [])
        dlg = ColumnsDialog(section, list(labels.items()), hidden, self)
        if dlg.exec():
            hidden_map = dict(self._view_settings.get("hidden_columns") or {})
            hidden_map[section] = dlg.hidden_keys()
            self._view_settings["hidden_columns"] = hidden_map
            try:
                self.api.put("/api/permissions/view", json_body={"hidden_columns": hidden_map})
            except ApiError as exc:
                QMessageBox.warning(self, "Ошибка", exc.message)
            self._apply_hidden_columns()

    def _apply_hidden_columns(self) -> None:
        hidden_map = self._view_settings.get("hidden_columns") or {}

        def apply_section_view(view, section, labels):
            hidden = set(hidden_map.get(section, []))
            cols = [(k, v) for k, v in labels.items() if k not in hidden]
            target = view.section if hasattr(view, "section") else view
            if hasattr(target, "table"):
                target.table.set_columns(cols)
                if hasattr(target, "reload"):
                    target.reload()

        apply_section_view(self.contracts_view, Section.CONTRACTS.value, CONTRACT_FIELD_LABELS)
        apply_section_view(self.counterparties_view, Section.COUNTERPARTIES.value, COUNTERPARTY_FIELD_LABELS)
        apply_section_view(self.employees_view, Section.EMPLOYEES.value, EMPLOYEE_FIELD_LABELS)
        apply_section_view(self.services_view, Section.SERVICES.value, SERVICE_FIELD_LABELS)

    def _reload_current(self) -> None:
        if self.nav.count():
            self.nav.setCurrentRow(0)
            w = self.stack.currentWidget()
            if hasattr(w, "reload"):
                w.reload()

    def _logout(self) -> None:
        clear_token()
        self.close()
