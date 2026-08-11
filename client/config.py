from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Optional

from pydantic import BaseModel


class ClientConfig(BaseModel):
    server_url: str = "http://127.0.0.1:8765"
    username: str = ""
    remember_username: bool = True


def config_path() -> Path:
    path = Path.home() / ".ksy_manager_client"
    path.mkdir(parents=True, exist_ok=True)
    return path / "config.json"


def load_config() -> ClientConfig:
    path = config_path()
    if path.exists():
        try:
            return ClientConfig.model_validate_json(path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return ClientConfig()


def save_config(cfg: ClientConfig) -> None:
    config_path().write_text(cfg.model_dump_json(indent=2), encoding="utf-8")


def session_path() -> Path:
    return config_path().parent / "session.json"


def save_token(token: str) -> None:
    session_path().write_text(json.dumps({"token": token}), encoding="utf-8")


def load_token() -> Optional[str]:
    path = session_path()
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8")).get("token")
    except Exception:
        return None


def clear_token() -> None:
    path = session_path()
    if path.exists():
        path.unlink()