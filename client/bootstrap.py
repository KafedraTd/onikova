from __future__ import annotations

import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

from client.api_client import ApiClient, ApiError
from client.config import load_config, load_token, save_config, save_token
from server.config import settings

ROOT = Path(__file__).resolve().parent.parent

DEV_USERNAME = settings.default_admin_username
DEV_PASSWORD = settings.default_admin_password
DEV_SERVER = "http://127.0.0.1:8765"


def try_restore_session(server_url: Optional[str] = None) -> tuple[Optional[ApiClient], Optional[dict]]:
    cfg = load_config()
    url = (server_url or cfg.server_url or DEV_SERVER).rstrip("/")
    token = load_token()
    if not token:
        return None, None
    api = ApiClient(base_url=url, token=token)
    try:
        api.health()
        user = api.me()
        return api, user
    except Exception:
        api.close()
        return None, None


def login_with_password(server_url: str, username: str, password: str) -> tuple[ApiClient, dict]:
    api = ApiClient(base_url=server_url.rstrip("/"))
    api.health()
    token = api.login(username, password)
    user = api.me()
    cfg = load_config()
    cfg.server_url = server_url.rstrip("/")
    cfg.username = username
    save_config(cfg)
    save_token(token)
    return api, user


def wait_for_server(url: str, timeout_sec: float = 20.0) -> bool:
    deadline = time.time() + timeout_sec
    while time.time() < deadline:
        try:
            ApiClient(base_url=url).health()
            return True
        except Exception:
            time.sleep(0.3)
    return False


def start_local_server() -> subprocess.Popen:
    creationflags = 0
    if sys.platform == "win32":
        creationflags = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
    proc = subprocess.Popen(
        [sys.executable, str(ROOT / "run_server.py")],
        cwd=str(ROOT),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=creationflags,
    )
    return proc


def ensure_local_server(url: str = DEV_SERVER) -> Optional[subprocess.Popen]:
    """If local server is down, start it in background. Returns process if we started it."""
    try:
        ApiClient(base_url=url).health()
        return None
    except Exception:
        pass
    proc = start_local_server()
    if not wait_for_server(url):
        proc.terminate()
        raise RuntimeError(
            f"Не удалось запустить локальный сервер на {url}. "
            "Проверьте, не занят ли порт 8765."
        )
    return proc


def stop_process(proc: Optional[subprocess.Popen]) -> None:
    if not proc:
        return
    try:
        proc.terminate()
        proc.wait(timeout=5)
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def dev_bootstrap(auto_server: bool = True) -> tuple[ApiClient, dict, Optional[subprocess.Popen]]:
    """Start server if needed and login as director without UI."""
    started: Optional[subprocess.Popen] = None
    if auto_server:
        started = ensure_local_server(DEV_SERVER)
    api, user = try_restore_session(DEV_SERVER)
    if api and user:
        return api, user, started
    api, user = login_with_password(DEV_SERVER, DEV_USERNAME, DEV_PASSWORD)
    return api, user, started
