"""Application configuration for Twiggy Genie.

Credentials (API keys, database URLs, app secrets) come from environment variables / `.env`.
Model IDs and commerce constants live here as application configuration.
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
    environment: str = Field(
        default_factory=lambda: "production" if os.getenv("VERCEL_ENV") == "production" else "development"
    )
    app_base_url: str = Field(
        default_factory=lambda: (
            f"https://{os.getenv('VERCEL_PROJECT_PRODUCTION_URL') or os.getenv('VERCEL_URL')}"
            if (os.getenv("VERCEL_PROJECT_PRODUCTION_URL") or os.getenv("VERCEL_URL"))
            else "http://localhost:8000"
        )
    )
    cors_origins: str = "http://localhost:5173,http://localhost:8000"
    cookie_secure: bool = Field(
        default_factory=lambda: bool(os.getenv("VERCEL") or os.getenv("RENDER"))
    )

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

    # Commerce policy & ETA configuration
    eta_speed_kmh: float = 20.0
    strict_hours_enforcement: bool = False
    token_ttl_days: int = 45
    web_session_ttl_days: int = 14
    order_confirmation_ttl_seconds: int = 300
    sim_accepted_seconds: int = 8
    sim_preparing_seconds: int = 20
    sim_out_for_delivery_seconds: int = 45
    sim_delivered_seconds: int = 90

    # Rate limiting (configurable; eval limit kept high for normal grading traffic)
    eval_rate_limit_per_min: int = 120
    mcp_rate_limit_per_min: int = 120
    login_rate_limit_per_min: int = 10
    signup_rate_limit_per_min: int = 30
    chat_rate_limit_per_user_hour: int = 30
    chat_rate_limit_per_ip_hour: int = 60
    chat_daily_cap_per_user: int = 100
    chat_max_message_chars: int = 4000

    # Application-managed Gemini model configuration (verified across both projects)
    gemini_primary_model: str = "gemini-3.5-flash-lite"
    gemini_fallback_model: str = "gemini-3.1-flash-lite"
    gemini_api_base_url: str = "https://generativelanguage.googleapis.com/v1beta"
    llm_timeout_seconds: float = 15.0
    llm_primary_cooldown_seconds: float = 60.0

    # Group ordering & Time/Weather context configuration (Phase 11)
    group_join_rate_limit_per_min: int = 20
    group_default_expiry_minutes: int = 120
    group_max_participants: int = 12
    weather_provider: str = "open_meteo"
    weather_cache_ttl_seconds: int = 1800
    weather_timeout_seconds: float = 3.0

    @property
    def cors_origin_list(self) -> list[str]:
        origins = [o.strip() for o in self.cors_origins.split(",") if o.strip()]
        for env_host in (os.getenv("VERCEL_URL"), os.getenv("VERCEL_PROJECT_PRODUCTION_URL"), os.getenv("RENDER_EXTERNAL_HOSTNAME")):
            if env_host:
                cand = f"https://{env_host.strip()}"
                if cand not in origins:
                    origins.append(cand)
        return origins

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
