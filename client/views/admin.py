from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from client.api_client import ApiClient, ApiError
from shared.constants import ROLE_LABELS, SECTION_FIELD_LABELS, SECTION_LABELS, Role, Section


class UserEditDialog(QDialog):
    def __init__(self, parent=None, user: dict | None = None):
        super().__init__(parent)
        self.setWindowTitle("Пользователь")
        self.username = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.full_name = QLineEdit()
        self.contacts = QLineEdit()
        self.role = QComboBox()
        for r in Role:
            self.role.addItem(ROLE_LABELS[r], r.value)
        self.active = QCheckBox("Активен")
        self.active.setChecked(True)

        form = QFormLayout()
        form.addRow("Логин:", self.username)
        form.addRow("Ключ (пароль):", self.password)
        form.addRow("ФИО:", self.full_name)
        form.addRow("Контакты:", self.contacts)
        form.addRow("Должность:", self.role)
        form.addRow(self.active)

        if user:
            self.username.setText(user.get("username", ""))
            self.username.setEnabled(False)
            self.full_name.setText(user.get("full_name", ""))
            self.contacts.setText(user.get("contacts", ""))
            idx = self.role.findData(user.get("role"))
            if idx >= 0:
                self.role.setCurrentIndex(idx)
            self.active.setChecked(bool(user.get("is_active", True)))
            self.password.setPlaceholderText("Оставьте пустым, чтобы не менять")

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def payload(self, creating: bool) -> dict:
        data = {
            "full_name": self.full_name.text().strip(),
            "contacts": self.contacts.text().strip(),
            "role": self.role.currentData(),
            "is_active": self.active.isChecked(),
        }
        pwd = self.password.text()
        if creating:
            data["username"] = self.username.text().strip()
            data["password"] = pwd
        elif pwd:
            data["password"] = pwd
        return data


class UsersAdminView(QWidget):
    def __init__(self, api: ApiClient, parent=None):
        super().__init__(parent)
        self.api = api
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["ID", "Логин", "ФИО", "Должность", "Активен"])
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        self.table.horizontalHeader().setStretchLastSection(True)

        self.btn_add = QPushButton("Создать")
        self.btn_add.setObjectName("primaryButton")
        self.btn_edit = QPushButton("Изменить")
        self.btn_del = QPushButton("Удалить")
        self.btn_del.setObjectName("dangerButton")
        self.btn_add.clicked.connect(self._add)
        self.btn_edit.clicked.connect(self._edit)
        self.btn_del.clicked.connect(self._delete)

        bar = QHBoxLayout()
        bar.addWidget(self.btn_add)
        bar.addWidget(self.btn_edit)
        bar.addWidget(self.btn_del)
        bar.addStretch()

        layout = QVBoxLayout(self)
        layout.addLayout(bar)
        layout.addWidget(self.table)
        self._users: list[dict] = []

    def reload(self) -> None:
        try:
            self._users = self.api.get("/api/users") or []
            self.table.setRowCount(len(self._users))
            for r, u in enumerate(self._users):
                role = u.get("role")
                label = ROLE_LABELS.get(Role(role), role) if role else ""
                vals = [u.get("id"), u.get("username"), u.get("full_name"), label, "Да" if u.get("is_active") else "Нет"]
                for c, v in enumerate(vals):
                    self.table.setItem(r, c, QTableWidgetItem(str(v)))
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)

    def _selected(self) -> dict | None:
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return None
        return self._users[rows[0].row()]

    def _add(self) -> None:
        dlg = UserEditDialog(self)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        data = dlg.payload(True)
        if not data.get("username") or not data.get("password"):
            QMessageBox.warning(self, "Ошибка", "Логин и ключ обязательны")
            return
        try:
            self.api.post("/api/users", json_body=data)
            self.reload()
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)

    def _edit(self) -> None:
        user = self._selected()
        if not user:
            return
        dlg = UserEditDialog(self, user)
        if dlg.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self.api.put(f"/api/users/{user['id']}", json_body=dlg.payload(False))
            self.reload()
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)

    def _delete(self) -> None:
        user = self._selected()
        if not user:
            return
        if QMessageBox.question(self, "Подтверждение", f"Удалить пользователя {user['username']}?") != QMessageBox.StandardButton.Yes:
            return
        try:
            self.api.delete(f"/api/users/{user['id']}")
            self.reload()
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)


class PermissionsAdminView(QWidget):
    def __init__(self, api: ApiClient, parent=None):
        super().__init__(parent)
        self.api = api
        self.tabs = QTabWidget()
        self.role_tab = QWidget()
        self.user_tab = QWidget()
        self.tabs.addTab(self.role_tab, "По должностям")
        self.tabs.addTab(self.user_tab, "По пользователям")

        # Role tab
        self.role_combo = QComboBox()
        for r in Role:
            self.role_combo.addItem(ROLE_LABELS[r], r.value)
        self.section_combo = QComboBox()
        for s in Section:
            self.section_combo.addItem(SECTION_LABELS.get(s, s.value), s.value)
        self.can_access = QCheckBox("Доступ к разделу")
        self.can_create = QCheckBox("Создание")
        self.can_update = QCheckBox("Редактирование")
        self.can_delete = QCheckBox("Удаление")
        self.columns_list = QListWidget()
        self.columns_list.setSelectionMode(QListWidget.SelectionMode.MultiSelection)
        self.btn_save_role = QPushButton("Сохранить права должности")
        self.btn_save_role.setObjectName("primaryButton")
        self.btn_save_role.clicked.connect(self._save_role)
        self.role_combo.currentIndexChanged.connect(self._load_role)
        self.section_combo.currentIndexChanged.connect(self._load_role)

        rf = QFormLayout()
        rf.addRow("Должность:", self.role_combo)
        rf.addRow("Раздел:", self.section_combo)
        rf.addRow(self.can_access)
        rf.addRow(self.can_create)
        rf.addRow(self.can_update)
        rf.addRow(self.can_delete)
        rf.addRow("Видимые колонки/поля:", self.columns_list)
        rl = QVBoxLayout(self.role_tab)
        rl.addLayout(rf)
        rl.addWidget(self.btn_save_role)

        # User overrides
        self.user_combo = QComboBox()
        self.user_section = QComboBox()
        for s in Section:
            self.user_section.addItem(SECTION_LABELS.get(s, s.value), s.value)
        self.u_access = QCheckBox("Переопределить доступ")
        self.u_access_val = QCheckBox("Доступ разрешён")
        self.u_create = QCheckBox("Переопределить создание")
        self.u_create_val = QCheckBox("Создание разрешено")
        self.u_update = QCheckBox("Переопределить редактирование")
        self.u_update_val = QCheckBox("Редактирование разрешено")
        self.u_delete = QCheckBox("Переопределить удаление")
        self.u_delete_val = QCheckBox("Удаление разрешено")
        self.btn_save_user = QPushButton("Сохранить оверрайд пользователя")
        self.btn_save_user.setObjectName("primaryButton")
        self.btn_clear_user = QPushButton("Сбросить оверрайд")
        self.btn_save_user.clicked.connect(self._save_user)
        self.btn_clear_user.clicked.connect(self._clear_user)

        uf = QFormLayout()
        uf.addRow("Пользователь:", self.user_combo)
        uf.addRow("Раздел:", self.user_section)
        uf.addRow(self.u_access)
        uf.addRow(self.u_access_val)
        uf.addRow(self.u_create)
        uf.addRow(self.u_create_val)
        uf.addRow(self.u_update)
        uf.addRow(self.u_update_val)
        uf.addRow(self.u_delete)
        uf.addRow(self.u_delete_val)
        ul = QVBoxLayout(self.user_tab)
        ul.addLayout(uf)
        ub = QHBoxLayout()
        ub.addWidget(self.btn_save_user)
        ub.addWidget(self.btn_clear_user)
        ul.addLayout(ub)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Настройка прав должностей и персональных оверрайдов"))
        layout.addWidget(self.tabs)
        self._role_rows: list[dict] = []

    def reload(self) -> None:
        try:
            self._role_rows = self.api.get("/api/permissions/roles") or []
            users = self.api.get("/api/users") or []
            self.user_combo.clear()
            for u in users:
                self.user_combo.addItem(f"{u['full_name']} ({u['username']})", u["id"])
            self._load_role()
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)

    def _populate_columns(self, section_value: str, selected: list[str]) -> None:
        self.columns_list.clear()
        try:
            section = Section(section_value)
        except ValueError:
            return
        labels = SECTION_FIELD_LABELS.get(section, {})
        for key, label in labels.items():
            item = QListWidgetItem(f"{label} ({key})")
            item.setData(Qt.ItemDataRole.UserRole, key)
            item.setSelected(key in selected if selected else True)
            self.columns_list.addItem(item)

    def _load_role(self) -> None:
        role = self.role_combo.currentData()
        section = self.section_combo.currentData()
        row = next((r for r in self._role_rows if r.get("role") == role and r.get("section") == section), None)
        if not row:
            self._populate_columns(section, [])
            return
        self.can_access.setChecked(bool(row.get("can_access")))
        self.can_create.setChecked(bool(row.get("can_create")))
        self.can_update.setChecked(bool(row.get("can_update")))
        self.can_delete.setChecked(bool(row.get("can_delete")))
        self._populate_columns(section, row.get("visible_columns") or [])

    def _save_role(self) -> None:
        role = self.role_combo.currentData()
        section = self.section_combo.currentData()
        cols = [i.data(Qt.ItemDataRole.UserRole) for i in self.columns_list.selectedItems()]
        payload = {
            "can_access": self.can_access.isChecked(),
            "can_create": self.can_create.isChecked(),
            "can_update": self.can_update.isChecked(),
            "can_delete": self.can_delete.isChecked(),
            "visible_columns": cols,
            "visible_fields": cols,
        }
        try:
            self.api.put(f"/api/permissions/roles/{role}/{section}", json_body=payload)
            self._role_rows = self.api.get("/api/permissions/roles") or []
            QMessageBox.information(self, "Права", "Сохранено")
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)

    def _save_user(self) -> None:
        user_id = self.user_combo.currentData()
        section = self.user_section.currentData()
        payload: dict = {"section": section}
        if self.u_access.isChecked():
            payload["can_access"] = self.u_access_val.isChecked()
        if self.u_create.isChecked():
            payload["can_create"] = self.u_create_val.isChecked()
        if self.u_update.isChecked():
            payload["can_update"] = self.u_update_val.isChecked()
        if self.u_delete.isChecked():
            payload["can_delete"] = self.u_delete_val.isChecked()
        try:
            self.api.put(f"/api/permissions/users/{user_id}", json_body=payload)
            QMessageBox.information(self, "Права", "Оверрайд сохранён")
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)

    def _clear_user(self) -> None:
        user_id = self.user_combo.currentData()
        section = self.user_section.currentData()
        try:
            self.api.delete(f"/api/permissions/users/{user_id}/{section}")
            QMessageBox.information(self, "Права", "Оверрайд сброшен")
        except ApiError as exc:
            QMessageBox.warning(self, "Ошибка", exc.message)


class ColumnsDialog(QDialog):
    def __init__(self, section: str, all_columns: list[tuple[str, str]], hidden: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Отображение колонок")
        self.list = QListWidget()
        for key, label in all_columns:
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, key)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Unchecked if key in hidden else Qt.CheckState.Checked
            )
            self.list.addItem(item)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel(f"Раздел: {section}"))
        layout.addWidget(self.list)
        layout.addWidget(buttons)

    def hidden_keys(self) -> list[str]:
        result = []
        for i in range(self.list.count()):
            item = self.list.item(i)
            if item.checkState() != Qt.CheckState.Checked:
                result.append(item.data(Qt.ItemDataRole.UserRole))
        return result