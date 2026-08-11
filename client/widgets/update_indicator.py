"""Кнопка-индикатор обновлений на панели меню."""

from __future__ import annotations

import webbrowser

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import QMessageBox, QPushButton, QWidget

from client.update_check import UpdateInfo, check_for_updates
from shared.version import APP_VERSION


class _UpdateWorker(QThread):
    finished_ok = Signal(object)  # UpdateInfo

    def run(self) -> None:
        self.finished_ok.emit(check_for_updates())


class UpdateIndicatorButton(QPushButton):
    """Показывает наличие обновления; по клику — подробности / ссылка на Release."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("updateIndicatorButton")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFlat(True)
        self._info: UpdateInfo | None = None
        self._worker: _UpdateWorker | None = None
        self.clicked.connect(self._on_click)
        self.set_idle()

    def set_idle(self) -> None:
        self.setText(f"v{APP_VERSION} · проверка…")
        self.setToolTip("Проверка обновлений на GitHub Releases")
        self.setProperty("updateState", "checking")
        self._repolish()

    def set_up_to_date(self, info: UpdateInfo) -> None:
        self._info = info
        self.setText(f"v{APP_VERSION} · актуально")
        self.setToolTip("Установлена актуальная версия")
        self.setProperty("updateState", "ok")
        self._repolish()

    def set_available(self, info: UpdateInfo) -> None:
        self._info = info
        self.setText(f"v{APP_VERSION} → v{info.latest} · обновить")
        self.setToolTip(f"Доступна версия {info.latest}. Нажмите, чтобы открыть страницу релиза.")
        self.setProperty("updateState", "available")
        self._repolish()

    def set_error(self, info: UpdateInfo) -> None:
        self._info = info
        self.setText(f"v{APP_VERSION} · нет связи")
        self.setToolTip(info.error or "Не удалось проверить обновления")
        self.setProperty("updateState", "error")
        self._repolish()

    def _repolish(self) -> None:
        self.style().unpolish(self)
        self.style().polish(self)

    def check_now(self) -> None:
        if self._worker and self._worker.isRunning():
            return
        self.set_idle()
        self._worker = _UpdateWorker(self)
        self._worker.finished_ok.connect(self._on_result)
        self._worker.start()

    def _on_result(self, info: object) -> None:
        assert isinstance(info, UpdateInfo)
        if info.error and not info.available:
            # если релизов ещё нет — считаем «актуально» мягко, но с подсказкой
            if "Релизов ещё нет" in info.error:
                info.latest = APP_VERSION
                self.set_up_to_date(info)
                self.setToolTip(info.error)
                return
            self.set_error(info)
            return
        if info.available:
            self.set_available(info)
        else:
            self.set_up_to_date(info)

    def _on_click(self) -> None:
        info = self._info
        if info is None:
            self.check_now()
            return
        if info.available:
            url = info.download_url or info.release_url
            notes = (info.notes or "").strip()
            msg = (
                f"Доступна версия {info.latest} (сейчас {info.current}).\n\n"
                "Перед обновлением остановите KSY-Server и сделайте копию папки:\n"
                "%USERPROFILE%\\.ksy_manager\\\n\n"
                "Скачайте zip релиза, распакуйте поверх папки программы и снова запустите сервер.\n"
                "Миграция БД выполнится автоматически при старте."
            )
            if notes:
                msg += f"\n\nЧто нового:\n{notes[:800]}"
            box = QMessageBox(self)
            box.setWindowTitle("Обновление KSY Manager")
            box.setIcon(QMessageBox.Icon.Information)
            box.setText(msg)
            open_btn = box.addButton("Открыть релиз", QMessageBox.ButtonRole.AcceptRole)
            box.addButton("Позже", QMessageBox.ButtonRole.RejectRole)
            box.exec()
            if box.clickedButton() is open_btn and url:
                webbrowser.open(url)
            return
        if info.error:
            QMessageBox.warning(self, "Обновления", info.error)
            self.check_now()
            return
        QMessageBox.information(
            self,
            "Обновления",
            f"Установлена актуальная версия {info.current}.",
        )
