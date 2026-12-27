"""Tests for application-managed Gemini model config and primary/fallback failover."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

import httpx
import pytest
from pydantic import SecretStr

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.agent.llm_adapter import GeminiAdapter, LLMUnavailableError
from app.core.config import Settings, get_settings


def test_model_ids_live_in_app_config_without_user_credentials(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY_PRIMARY", "test-primary")
    monkeypatch.setenv("GEMINI_API_KEY_FALLBACK", "test-fallback")
    get_settings.cache_clear()
    settings = get_settings()

    assert settings.gemini_primary_model == "gemini-3.5-flash-lite"
    assert settings.gemini_fallback_model == "gemini-3.1-flash-lite"
    assert settings.gemini_api_key_primary.get_secret_value() == "test-primary"
    assert settings.gemini_api_key_fallback.get_secret_value() == "test-fallback"


def test_primary_used_first_then_fallback_on_quota_and_errors() -> None:
    seen_keys: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        key = request.headers.get("x-goog-api-key") or request.url.params.get("key")
        seen_keys.append(key or "")
        if key == "primary-secret-key":
            return httpx.Response(429, json={"error": {"code": 429, "message": "quota exceeded"}})
        return httpx.Response(
            200,
            json={
                "candidates": [{"content": {"parts": [{"text": '{"diet":"veg"}'}]}}],
                "usageMetadata": {"totalTokenCount": 42},
            },
        )

    async def run() -> None:
        settings = Settings(
            _env_file=None,
            gemini_api_key_primary=SecretStr("primary-secret-key"),
            gemini_api_key_fallback=SecretStr("fallback-secret-key"),
        )
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            adapter = GeminiAdapter(settings=settings, client=client)
            res = await adapter.generate(
                "veg food",
                response_schema={"type": "OBJECT", "properties": {"diet": {"type": "STRING"}}},
            )
            assert res.key_slot == "fallback"
            assert res.model == "gemini-3.5-flash-lite"
            assert res.fallback_used is True
            assert json.loads(res.text) == {"diet": "veg"}
            assert seen_keys == ["primary-secret-key", "fallback-secret-key"]

            # Second call should skip cooling-down primary route on primary model and go straight to fallback
            res2 = await adapter.generate("veg food")
            assert res2.key_slot == "fallback"
            assert seen_keys == ["primary-secret-key", "fallback-secret-key", "fallback-secret-key"]

    asyncio.run(run())


def test_failover_on_timeout_and_all_failed_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        key = request.headers.get("x-goog-api-key") or request.url.params.get("key")
        if key == "primary-secret-key":
            raise httpx.ReadTimeout("timed out", request=request)
        return httpx.Response(503, json={"error": {"code": 503, "message": "unavailable"}})

    async def run() -> None:
        settings = Settings(
            _env_file=None,
            gemini_api_key_primary=SecretStr("primary-secret-key"),
            gemini_api_key_fallback=SecretStr("fallback-secret-key"),
        )
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            adapter = GeminiAdapter(settings=settings, client=client)
            with pytest.raises(LLMUnavailableError) as exc_info:
                await adapter.generate("hello")
            assert exc_info.value.error_category == "http_503"
            assert "primary-secret-key" not in str(exc_info.value)
            assert "fallback-secret-key" not in str(exc_info.value)

    asyncio.run(run())
