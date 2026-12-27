"""Provider-independent LLM adapter with Gemini primary/fallback key failover."""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from typing import Any

import httpx

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

_RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})


class LLMUnavailableError(RuntimeError):
    """Raised when all configured LLM keys/models fail or are unavailable."""

    def __init__(self, message: str, error_category: str = "provider_unavailable") -> None:
        super().__init__(message)
        self.error_category = error_category


@dataclass(frozen=True, slots=True)
class LLMResponse:
    """Structured outcome from an LLM generation call without secret material."""

    text: str
    model: str
    key_slot: str
    latency_ms: float
    total_tokens: int | None = None
    fallback_used: bool = False
    attempts: list[dict[str, Any]] = field(default_factory=list)


class GeminiAdapter:
    """Calls Gemini REST API trying the primary key first, then fallback key on failure.

    Model IDs are read from `Settings` (application config), never user credentials.
    Exhausted/failing primary keys enter a short cooldown so repeated calls do not
    hammer an already quota-limited project.
    """

    def __init__(
        self,
        settings: Settings | None = None,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._settings = settings or get_settings()
        self._external_client = client
        self._cooldown_until: dict[tuple[str, str], float] = {}

    def _key_slots(self) -> list[tuple[str, str]]:
        slots: list[tuple[str, str]] = []
        if self._settings.gemini_api_key_primary:
            val = self._settings.gemini_api_key_primary.get_secret_value().strip()
            if val:
                slots.append(("primary", val))
        if self._settings.gemini_api_key_fallback:
            val = self._settings.gemini_api_key_fallback.get_secret_value().strip()
            if val:
                slots.append(("fallback", val))
        return slots

    def _candidate_routes(self) -> list[tuple[str, str, str]]:
        """Build ordered (key_slot, api_key, model_id) routes."""
        slots = self._key_slots()
        if not slots:
            return []

        models = [self._settings.gemini_primary_model]
        if (
            self._settings.gemini_fallback_model
            and self._settings.gemini_fallback_model != self._settings.gemini_primary_model
        ):
            models.append(self._settings.gemini_fallback_model)

        now = time.monotonic()
        active: list[tuple[str, str, str]] = []
        cooling: list[tuple[str, str, str]] = []
        for model_id in models:
            for slot_name, api_key in slots:
                route = (slot_name, api_key, model_id)
                if self._cooldown_until.get((slot_name, model_id), 0.0) > now:
                    cooling.append(route)
                else:
                    active.append(route)
        return active + cooling

    @staticmethod
    def _build_payload(
        prompt: str,
        *,
        system_instruction: str | None = None,
        response_schema: dict[str, Any] | None = None,
        temperature: float = 0.0,
        max_output_tokens: int = 1024,
    ) -> dict[str, Any]:
        generation_config: dict[str, Any] = {
            "temperature": temperature,
            "maxOutputTokens": max_output_tokens,
        }
        if response_schema is not None:
            generation_config["responseMimeType"] = "application/json"
            generation_config["responseSchema"] = response_schema

        payload: dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": generation_config,
        }
        if system_instruction:
            payload["systemInstruction"] = {"parts": [{"text": system_instruction}]}
        return payload

    @staticmethod
    def _extract_text(body: dict[str, Any]) -> str:
        candidates = body.get("candidates") or []
        if not candidates:
            raise ValueError("missing candidates in Gemini response")
        parts = candidates[0].get("content", {}).get("parts") or []
        text = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
        if not text:
            raise ValueError("empty text in Gemini response")
        return text

    async def generate(
        self,
        prompt: str,
        *,
        system_instruction: str | None = None,
        response_schema: dict[str, Any] | None = None,
        temperature: float = 0.0,
        max_output_tokens: int = 1024,
    ) -> LLMResponse:
        """Generate text or schema-constrained JSON using primary->fallback failover."""
        routes = self._candidate_routes()
        if not routes:
            raise LLMUnavailableError(
                "No Gemini API keys are configured.",
                error_category="missing_credentials",
            )

        payload = self._build_payload(
            prompt,
            system_instruction=system_instruction,
            response_schema=response_schema,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )

        attempts: list[dict[str, Any]] = []
        last_category = "provider_unavailable"
        owns_client = self._external_client is None
        client = self._external_client or httpx.AsyncClient(
            timeout=self._settings.llm_timeout_seconds
        )

        try:
            for idx, (slot_name, api_key, model_id) in enumerate(routes):
                url = f"{self._settings.gemini_api_base_url}/models/{model_id}:generateContent"
                t0 = time.perf_counter()
                try:
                    resp = await client.post(
                        url,
                        headers={"x-goog-api-key": api_key},
                        json=payload,
                    )
                    latency_ms = round((time.perf_counter() - t0) * 1000, 1)

                    if resp.status_code == 200:
                        body = resp.json()
                        text = self._extract_text(body)
                        if response_schema is not None:
                            json.loads(text)
                        tokens = body.get("usageMetadata", {}).get("totalTokenCount")
                        fallback_used = idx > 0 or slot_name != "primary" or model_id != self._settings.gemini_primary_model
                        attempts.append(
                            {
                                "slot": slot_name,
                                "model": model_id,
                                "status": 200,
                                "latency_ms": latency_ms,
                                "tokens": tokens,
                            }
                        )
                        logger.info(
                            "llm_call_success slot=%s model=%s latency_ms=%.1f tokens=%s fallback=%s",
                            slot_name,
                            model_id,
                            latency_ms,
                            tokens,
                            fallback_used,
                        )
                        return LLMResponse(
                            text=text,
                            model=model_id,
                            key_slot=slot_name,
                            latency_ms=latency_ms,
                            total_tokens=tokens,
                            fallback_used=fallback_used,
                            attempts=attempts,
                        )

                    category = "quota_exhausted" if resp.status_code == 429 else f"http_{resp.status_code}"
                    last_category = category
                    attempts.append(
                        {
                            "slot": slot_name,
                            "model": model_id,
                            "status": resp.status_code,
                            "latency_ms": latency_ms,
                            "error": category,
                        }
                    )
                    if resp.status_code in _RETRYABLE_STATUS_CODES:
                        self._cooldown_until[(slot_name, model_id)] = (
                            time.monotonic() + self._settings.llm_primary_cooldown_seconds
                        )
                        logger.warning(
                            "llm_call_failover slot=%s model=%s status=%s category=%s",
                            slot_name,
                            model_id,
                            resp.status_code,
                            category,
                        )
                        continue
                    # Non-retryable client error (e.g. bad payload): stop immediately
                    raise LLMUnavailableError(
                        f"Gemini rejected request with status {resp.status_code}.",
                        error_category=category,
                    )

                except (httpx.TimeoutException, httpx.TransportError) as exc:
                    latency_ms = round((time.perf_counter() - t0) * 1000, 1)
                    last_category = "timeout" if isinstance(exc, httpx.TimeoutException) else "transport_error"
                    self._cooldown_until[(slot_name, model_id)] = (
                        time.monotonic() + self._settings.llm_primary_cooldown_seconds
                    )
                    attempts.append(
                        {
                            "slot": slot_name,
                            "model": model_id,
                            "status": None,
                            "latency_ms": latency_ms,
                            "error": last_category,
                        }
                    )
                    logger.warning(
                        "llm_call_failover slot=%s model=%s category=%s",
                        slot_name,
                        model_id,
                        last_category,
                    )
                    continue

                except (ValueError, json.JSONDecodeError):
                    latency_ms = round((time.perf_counter() - t0) * 1000, 1)
                    last_category = "malformed_response"
                    attempts.append(
                        {
                            "slot": slot_name,
                            "model": model_id,
                            "status": 200,
                            "latency_ms": latency_ms,
                            "error": last_category,
                        }
                    )
                    logger.warning(
                        "llm_call_failover slot=%s model=%s category=%s",
                        slot_name,
                        model_id,
                        last_category,
                    )
                    continue

            raise LLMUnavailableError(
                "All configured Gemini keys and fallback models failed or hit quota.",
                error_category=last_category,
            )
        finally:
            if owns_client:
                await client.aclose()
