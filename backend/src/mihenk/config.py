"""Uygulama ayarları. Tüm değerler `MIHENK_` önekli ortam değişkenlerinden okunur."""

from __future__ import annotations

import logging
import secrets
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

logger = logging.getLogger("mihenk")

_REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="MIHENK_", env_file=".env", extra="ignore")

    env: Literal["development", "production", "test"] = "development"
    secret_key: str = ""
    public_base_url: str = "http://localhost:8000"
    target_allowlist: str = "localhost,127.0.0.1"
    scenarios_dir: Path = _REPO_ROOT / "scenarios"
    # Canlı izleme sayfasında hazır seçenek olarak gösterilen örnek ajan adresi
    demo_agent_url: str = "http://127.0.0.1:8001"
    # Varsayılan: depo kökünde data/mihenk.db (SQLite). Compose PostgreSQL adresi verir.
    # Boş bırakılırsa koşular yalnızca bellekte tutulur ve oturum açma kullanılamaz.
    database_url: str = f"sqlite:///{(_REPO_ROOT / 'data' / 'mihenk.db').as_posix()}"
    database_auto_migrate: bool = True  # açılışta `mihenk db upgrade` eşdeğeri

    # Panel oturumu. production ortamında kapatılamaz.
    auth_enabled: bool = True
    admin_email: str = ""  # ikisi de verilirse açılışta bu yönetici oluşturulur/güncellenir
    admin_password: str = ""
    session_ttl_seconds: int = Field(default=8 * 3600, ge=300, le=7 * 86_400)
    cookie_secure: bool = False  # HTTPS arkasında true yapın
    # Panelin (Next.js) adresi; /live sayfasından bağlantı için
    panel_url: str = "http://localhost:3000"

    max_repeat: int = Field(default=50, ge=1, le=1000)
    request_timeout_seconds: float = Field(default=30.0, gt=0, le=600)
    max_tool_calls_per_attempt: int = Field(default=20, ge=1, le=500)
    token_ttl_seconds: int = Field(default=300, ge=10, le=86_400)

    @field_validator("public_base_url")
    @classmethod
    def _strip_slash(cls, v: str) -> str:
        return v.rstrip("/")

    @model_validator(mode="after")
    def _ensure_secret(self) -> Settings:
        if not self.secret_key:
            if self.env == "production":
                raise ValueError("MIHENK_SECRET_KEY production ortamında zorunludur")
            self.secret_key = secrets.token_urlsafe(48)
            logger.warning("MIHENK_SECRET_KEY boş; geçici rastgele anahtar üretildi.")
        if len(self.secret_key) < 32:
            raise ValueError("MIHENK_SECRET_KEY en az 32 karakter olmalı")
        if self.env == "production" and not self.auth_enabled:
            raise ValueError("production ortamında MIHENK_AUTH_ENABLED=false kullanılamaz")
        if self.auth_enabled and not self.database_url:
            raise ValueError("oturum açma için MIHENK_DATABASE_URL gerekir")
        return self

    @property
    def allowlist(self) -> set[str]:
        return {h.strip().lower() for h in self.target_allowlist.split(",") if h.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
