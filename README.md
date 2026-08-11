# KSY Manager

Десктопное клиент–серверное приложение управленческого учёта.

## Состав

- **KSY-Server** — API + SQLite БД на компьютере директора
- **KSY-Client** — тонкий клиент (директор / бухгалтер / декларант)

## Быстрый старт (разработка)

Обычный режим (два процесса):

```bat
python -m pip install -r requirements.txt
python run_server.py
python run_client.py
```

Режим вёрстки UI — **один** запуск, без окна логина и без отдельного терминала сервера:

```bat
.\venv\Scripts\Activate.ps1
python run_dev.py
```

Или `scripts\run_dev.bat`. Сервер поднимается в фоне; вход под `director` автоматический.  
После обычного входа клиент также восстанавливает сессию по сохранённому токену (без повторного ввода пароля), пока токен валиден.

### Учётка по умолчанию

- Логин: `director`
- Ключ: `director123`

Данные сервера: `%USERPROFILE%\.ksy_manager\` (`ksy.db`, папка `files`).

## Документация

- [docs/INSTALL.md](docs/INSTALL.md) — установка, Tailscale, сборка exe
- [docs/UPDATES.md](docs/UPDATES.md) — обновления через GitHub Releases