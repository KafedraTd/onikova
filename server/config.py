from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="KSY_", env_file=".env", extra="ignore")

    app_name: str = "KSY Manager"
    secret_key: str = "change-me-in-production-ksy-manager-secret"
    access_token_expire_minutes: int = 60 * 12
    host: str = "0.0.0.0"
    port: int = 8765
    data_dir: Path = Path.home() / ".ksy_manager"
    default_admin_username: str = "director"
    default_admin_password: str = "director123"
    default_admin_full_name: str = "Директор"


settings = Settings()


def ensure_data_dirs() -> None:
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    (settings.data_dir / "files").mkdir(parents=True, exist_ok=True)
    (settings.data_dir / "files" / "contracts").mkdir(parents=True, exist_ok=True)


def db_path() -> Path:
    return settings.data_dir / "ksy.db"


def database_url() -> str:
    return f"sqlite:///{db_path().as_posix()}"