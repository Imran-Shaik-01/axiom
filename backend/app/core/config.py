from functools import lru_cache
from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ folder (config.py -> core -> app -> backend)
BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Axiom API"
    app_version: str = "0.1.0"
    environment: str = "development"
    debug: bool = False
    api_prefix: str = "/api/v1"
    # Comma-separated list of allowed frontend origins
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    # MongoDB. SecretStr keeps the connection string out of logs and reprs.
    mongodb_uri: SecretStr = SecretStr("")
    mongodb_db: str = "axiom"

    # Firebase Authentication (the project ID is public, not a secret)
    firebase_project_id: str = ""

    # Master key (32 random bytes, base64) used to encrypt users' provider API keys.
    # Never log it, never commit it. Losing it makes every stored key unreadable.
    encryption_key: SecretStr = SecretStr("")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
