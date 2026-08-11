"""Единая версия приложения (клиент + сервер в одном релизе для директора)."""

from __future__ import annotations

# Меняйте при каждом релизе. Формат: MAJOR.MINOR.PATCH
# Тег на GitHub: v{APP_VERSION}, например v1.0.0
APP_VERSION = "1.0.0"

# Репозиторий релизов
GITHUB_OWNER = "KafedraTd"
GITHUB_REPO = "onikova"

# Имя ассета в Release (zip для директора: Server + Client)
RELEASE_ASSET_PREFIX = "KSY-Manager-Director-"
