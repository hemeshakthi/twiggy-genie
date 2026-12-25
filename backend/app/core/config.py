"""Application configuration for Twiggy Genie.

Credentials (API keys, database URLs) come from environment variables / `.env`.
Model IDs live here as application configuration so callers do not supply them.
"""

from __future__ import annotations

import json
import os
import socket
import urllib.request
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_ROOT_DIR = _BACKEND_DIR.parent
_ENV_FILES = (str(_ROOT_DIR / ".env"), str(_BACKEND_DIR / ".env"))


def normalize_postgres_url(raw_url: str, *, driver: str = "psycopg") -> str:
    """Normalize a Postgres connection URL for SQLAlchemy + psycopg v3."""
    url = raw_url.strip()
    if url.startswith("postgres://"):
        url = "postgresql://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        url = f"postgresql+{driver}://" + url[len("postgresql://") :]

    parsed = urlparse(url)
    query = dict(parse_qsl(parsed.query, keep_blank_values=True))
    # psycopg v3 supports sslmode=require; channel_binding can fail on some proxies/poolers if unsupported,
    # so keep sslmode=require and drop channel_binding only if empty/unsupported — test directly with Neon.
    if "sslmode" not in query and parsed.hostname and "neon.tech" in parsed.hostname:
        query["sslmode"] = "require"
    return urlunparse(parsed._replace(query=urlencode(query)))


def resolve_connect_args(database_url: str) -> dict[str, Any]:
    """Return `connect_args` for psycopg3, falling back to DoH if local OS DNS refuses Neon."""
    host = urlparse(database_url).hostname
    if not host:
        return {}
    try:
        socket.getaddrinfo(host, 5432)
        return {}
    except socket.gaierror:
        # Local DNS resolver refused lookup; resolve A record via DoH while keeping TLS SNI host intact.
        try:
            with urllib.request.urlopen(
                f"https://dns.google/resolve?name={host}&type=A",
                timeout=5,
            ) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            for answer in data.get("Answer", []):
                if answer.get("type") == 1 and answer.get("data"):
                    return {"hostaddr": answer["data"]}
        except Exception:
            return {}
    return {}


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables and `.env` files."""

    model_config = SettingsConfigDict(
        env_file=_ENV_FILES,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Twiggy Genie"
    environment: str = "development"

    # Credentials (supplied via .env / environment)
    gemini_api_key_primary: SecretStr | None = Field(default=None)
    gemini_api_key_fallback: SecretStr | None = Field(default=None)
    database_url: SecretStr | None = Field(default=None)
    database_url_unpooled: SecretStr | None = Field(default=None)
    neon_branch: str | None = Field(default=None)
    neon_branch_id: str | None = Field(default=None)

    # Database pooling settings (serverless-safe defaults)
    db_use_null_pool: bool = Field(default_factory=lambda: bool(os.getenv("VERCEL")))
    db_pool_size: int = 5
    db_max_overflow: int = 5
    db_pool_recycle_seconds: int = 300

    # Application-managed Gemini model configuration (verified across both projects)
    gemini_primary_model: str = "gemini-3.5-flash-lite"
    gemini_fallback_model: str = "gemini-3.1-flash-lite"
    gemini_api_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    llm_timeout_seconds: float = 15.0
    llm_primary_cooldown_seconds: float = 60.0

    # /api/chat quota protection (independent of /api/eval/token & /mcp)
    chat_rate_limit_per_user_hour: int = 30
    chat_rate_limit_per_ip_hour: int = 60
    chat_daily_cap_per_user: int = 100
    chat_max_message_chars: int = 4000

    def sqlalchemy_database_url(self, *, unpooled: bool = False) -> str:
        """Return SQLAlchemy-ready Postgres URL without logging or exposing secrets."""
        secret = (
            self.database_url_unpooled
            if (unpooled and self.database_url_unpooled is not None)
            else self.database_url
        )
        if secret is None or not secret.get_secret_value().strip():
            raise RuntimeError("DATABASE_URL is not configured.")
        return normalize_postgres_url(secret.get_secret_value(), driver="psycopg")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
