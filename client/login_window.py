from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
)

from client.api_client import ApiClient, ApiError
from client.config import load_config, save_config, save_token


class LoginDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("KSY Manager — Вход")
        self.setMinimumWidth(420)
        self.api: ApiClient | None = None
        self.user: dict | None = None

        cfg = load_config()
        self.server_edit = QLineEdit(cfg.server_url)
        self.user_edit = QLineEdit(cfg.username)
        self.pass_edit = QLineEdit()
        self.pass_edit.setEchoMode(QLineEdit.EchoMode.Password)

        form = QFormLayout()
        form.addRow("Адрес сервера:", self.server_edit)
        form.addRow("Логин:", self.user_edit)
        form.addRow("Ключ (пароль):", self.pass_edit)

        self.status = QLabel("")
        self.status.setStyleSheet("color: #b91c1c;")

        self.btn_login = QPushButton("Войти")
        self.btn_login.setObjectName("primaryButton")
        self.btn_login.clicked.connect(self._login)
        self.btn_cancel = QPushButton("Отмена")
        self.btn_cancel.clicked.connect(self.reject)

        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(self.btn_cancel)
        buttons.addWidget(self.btn_login)

        title = QLabel("KSY Manager")
        title.setObjectName("pageTitle")
        subtitle = QLabel("Вход в систему")
        subtitle.setObjectName("pageSubtitle")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(10)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(4)
        layout.addLayout(form)
        layout.addWidget(self.status)
        layout.addStretch()
        layout.addLayout(buttons)

        self.pass_edit.returnPressed.connect(self._login)

    def _login(self) -> None:
        server = self.server_edit.text().strip().rstrip("/")
        username = self.user_edit.text().strip()
        password = self.pass_edit.text()
        if not server or not username or not password:
            self.status.setText("Заполните все поля")
            return
        try:
            api = ApiClient(base_url=server)
            api.health()
            token = api.login(username, password)
            user = api.me()
        except ApiError as exc:
            self.status.setText(exc.message)
            return
        except Exception as exc:
            self.status.setText(f"Не удалось подключиться: {exc}")
            return

        cfg = load_config()
        cfg.server_url = server
        cfg.username = username
        save_config(cfg)
        save_token(token)
        self.api = api
        self.user = user
        self.accept()
