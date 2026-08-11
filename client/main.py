from __future__ import annotations

import argparse
import atexit
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from PySide6.QtWidgets import QApplication, QDialog, QMessageBox

from client.bootstrap import stop_process, try_restore_session
from client.login_window import LoginDialog
from client.main_window import MainWindow
from client.theme import apply_app_theme


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="KSY Manager Client")
    parser.add_argument(
        "--dev",
        action="store_true",
        help="Режим вёрстки: автологин director + автозапуск локального сервера",
    )
    parser.add_argument(
        "--no-server",
        action="store_true",
        help="Не поднимать сервер автоматически (только для --dev)",
    )
    parser.add_argument(
        "--force-login",
        action="store_true",
        help="Всегда показывать окно входа (не восстанавливать сессию)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    app = QApplication(sys.argv)
    app.setApplicationName("KSY Manager")
    app.setOrganizationName("KSY")
    apply_app_theme(app)

    server_proc = None
    api = None
    user = None

    if args.dev:
        try:
            from client.bootstrap import dev_bootstrap

            api, user, server_proc = dev_bootstrap(auto_server=not args.no_server)
            atexit.register(stop_process, server_proc)
        except Exception as exc:
            QMessageBox.critical(None, "Dev-режим", str(exc))
            sys.exit(1)
    else:
        if not args.force_login:
            api, user = try_restore_session()
        if not api or not user:
            login = LoginDialog()
            if login.exec() != QDialog.DialogCode.Accepted:
                sys.exit(0)
            api, user = login.api, login.user

    window = MainWindow(api, user)
    if args.dev:
        window.setWindowTitle(window.windowTitle() + " [DEV]")
    window.show()
    code = app.exec()
    stop_process(server_proc)
    if api:
        api.close()
    sys.exit(code)


if __name__ == "__main__":
    main()
