from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = "sqlite:///./labnet.db"
    upload_dir: Path = Path("./uploads")
    ping_timeout_seconds: int = 1
    ping_retries: int = 1
    refresh_all_concurrency: int = 5
    refresh_all_batch_delay_ms: int = 200
    rediscovery_concurrency: int = 10
    rediscovery_timeout_ms: int = 800
    rediscovery_max_hosts: int = 4096
    status_stale_after_hours: int = 24
    allow_public_subnet_scans: bool = False

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
