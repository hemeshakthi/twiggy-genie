"""Context suggestions service: IST meal-period + pluggable Open-Meteo WeatherAdapter with honest time-only fallback."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Literal, Protocol
from zoneinfo import ZoneInfo

import httpx
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.models.group_context import WeatherCache
from app.models.users import Profile, User
from app.schemas.group_context import SuggestionDishOut, SuggestionsResponse, WeatherSnapshotOut
from app.services.ontology_service import get_ontology
from app.services.search_service import search_dishes

IST = ZoneInfo("Asia/Kolkata")

_WMO_CODE_LABELS: dict[int, tuple[str, bool]] = {
    0: ("Clear sky", False),
    1: ("Mainly clear", False),
    2: ("Partly cloudy", False),
    3: ("Overcast", False),
    45: ("Fog", False),
    48: ("Depositing rime fog", False),
    51: ("Light drizzle", True),
    53: ("Moderate drizzle", True),
    55: ("Dense drizzle", True),
    61: ("Slight rain", True),
    63: ("Moderate rain", True),
    65: ("Heavy rain", True),
    80: ("Slight rain showers", True),
    81: ("Moderate rain showers", True),
    82: ("Violent rain showers", True),
    95: ("Thunderstorm", True),
    96: ("Thunderstorm with hail", True),
    99: ("Heavy thunderstorm", True),
}

_RAIN_COMFORT_CONCEPTS = frozenset({
    "masala-dosa",
    "mysore-masala-dosa",
    "medu-vada",
    "vada-pav",
    "pav-bhaji",
    "millet-khichdi",
    "dal-makhani",
    "paneer-butter-masala",
    "aloo-paratha",
})
_WARM_WEATHER_LIGHT_CONCEPTS = frozenset({
    "fruit-custard",
    "quinoa-salad",
    "paneer-tikka-salad",
    "rasmalai",
    "sprouts-chaat",
    "bhel-puri",
    "pani-puri",
    "lemon-rice",
})


class WeatherAdapter(Protocol):
    """Pluggable weather adapter returning cached/live snapshot or None + failure reason."""

    async def get_weather(
        self,
        db: AsyncSession,
        *,
        city: str,
        lat: float,
        lng: float,
        settings: Settings,
    ) -> tuple[WeatherSnapshotOut | None, str | None]: ...


def resolve_ist_meal_period(
    now_ist: datetime | None = None,
) -> tuple[Literal["breakfast", "lunch", "snacks", "dinner"], str, str]:
    cur = (now_ist or datetime.now(IST)).astimezone(IST)
    hr = cur.hour
    formatted_time = cur.strftime("%d %b %Y, %I:%M %p IST")
    if 5 <= hr < 11:
        return "breakfast", "Breakfast (05:00–10:59 IST)", formatted_time
    if 11 <= hr < 16:
        return "lunch", "Lunch (11:00–15:59 IST)", formatted_time
    if 16 <= hr < 19:
        return "snacks", "Evening Snacks (16:00–18:59 IST)", formatted_time
    return "dinner", "Dinner (19:00–04:59 IST)", formatted_time


class OpenMeteoWeatherAdapter:
    """Open-Meteo non-commercial adapter (CC BY 4.0) with DB caching & clean fallback."""

    PROVIDER_LABEL = "Open-Meteo (CC BY 4.0 non-commercial)"
    ATTRIBUTION_URL = "https://open-meteo.com/"

    async def get_weather(
        self,
        db: AsyncSession,
        *,
        city: str,
        lat: float,
        lng: float,
        settings: Settings,
    ) -> tuple[WeatherSnapshotOut | None, str | None]:
        if settings.weather_provider != "open_meteo":
            return None, "Weather integration disabled in configuration; showing time-of-day suggestions."

        now = datetime.now(timezone.utc)
        cached = (
            await db.execute(select(WeatherCache).where(WeatherCache.city == city))
        ).scalar_one_or_none()
        if cached is not None and cached.expires_at > now:
            return (
                WeatherSnapshotOut(
                    city=cached.city,
                    provider=cached.provider,
                    attribution_url=self.ATTRIBUTION_URL,
                    condition=cached.condition,
                    temp_c=cached.temp_c,
                    is_raining=cached.is_raining,
                    weather_code=cached.weather_code,
                    fetched_at=cached.fetched_at,
                ),
                None,
            )

        url = (
            "https://api.open-meteo.com/v1/forecast"
            f"?latitude={lat:.4f}&longitude={lng:.4f}&current=temperature_2m,weather_code"
        )
        try:
            async with httpx.AsyncClient(timeout=settings.weather_timeout_seconds) as client:
                resp = await client.get(url)
                resp.raise_for_status()
                payload = resp.json()
            current = payload.get("current") or {}
            temp_c = float(current["temperature_2m"])
            wcode = int(current.get("weather_code", 0))
            cond_label, is_raining = _WMO_CODE_LABELS.get(
                wcode, ("Showers" if wcode >= 50 else "Partly cloudy", wcode >= 50)
            )
            expires_at = now + timedelta(seconds=settings.weather_cache_ttl_seconds)
            await db.execute(
                pg_insert(WeatherCache)
                .values(
                    city=city,
                    provider=self.PROVIDER_LABEL,
                    condition=cond_label,
                    temp_c=temp_c,
                    is_raining=is_raining,
                    weather_code=wcode,
                    fetched_at=now,
                    expires_at=expires_at,
                )
                .on_conflict_do_update(
                    index_elements=["city"],
                    set_={
                        "provider": self.PROVIDER_LABEL,
                        "condition": cond_label,
                        "temp_c": temp_c,
                        "is_raining": is_raining,
                        "weather_code": wcode,
                        "fetched_at": now,
                        "expires_at": expires_at,
                    },
                )
            )
            await db.commit()
            return (
                WeatherSnapshotOut(
                    city=city,
                    provider=self.PROVIDER_LABEL,
                    attribution_url=self.ATTRIBUTION_URL,
                    condition=cond_label,
                    temp_c=temp_c,
                    is_raining=is_raining,
                    weather_code=wcode,
                    fetched_at=now,
                ),
                None,
            )
        except Exception:
            return None, "Live weather is temporarily unavailable or timed out — showing time-of-day suggestions."


async def get_context_suggestions(
    db: AsyncSession,
    user: User,
    profile: Profile,
    settings: Settings,
    *,
    opt_out_override: bool | None = None,
    now_ist: datetime | None = None,
    weather_adapter: WeatherAdapter | None = None,
) -> SuggestionsResponse:
    """Rank strictly policy-eligible dishes using curator IST meal periods and optional real weather."""
    opted_out = bool(profile.suggestions_opt_out) if opt_out_override is None else opt_out_override
    meal_period, meal_label, ist_str = resolve_ist_meal_period(now_ist)

    weather: WeatherSnapshotOut | None = None
    unavail_reason: str | None = None
    if opted_out:
        unavail_reason = "Weather personalization opted out by your preference."
    else:
        adapter = weather_adapter or OpenMeteoWeatherAdapter()
        weather, unavail_reason = await adapter.get_weather(
            db,
            city=profile.city,
            lat=float(profile.lat),
            lng=float(profile.lng),
            settings=settings,
        )

    # Strict hard filters via search_dishes first (never relaxes diet, allergen, budget, or open rules)
    ontology = get_ontology()
    meal_concepts = sorted(
        cid for cid, entry in ontology.items() if meal_period in entry.meal_periods
    )
    sr = await search_dishes(
        db,
        profile,
        settings,
        q="",
        max_price=profile.budget,
        open_only=True,
        llm_concept_ids=meal_concepts,
        meal_period=meal_period,
        limit=24,
    )
    eligible_dishes = [d for d in sr.results if d.allowed and d.concept_id in meal_concepts]

    def _score_and_explain(d) -> tuple[float, SuggestionDishOut]:
        base = float(d.rating or 3.5)
        reasons = [f"Tagged for {meal_label} (curator meal period)"]
        if weather is not None:
            if weather.is_raining and d.concept_id in _RAIN_COMFORT_CONCEPTS:
                base += 1.5
                reasons.append(f"Warm rainy-weather pick ({weather.condition}, {round(weather.temp_c)}°C)")
            elif weather.temp_c >= 30.0 and d.concept_id in _WARM_WEATHER_LIGHT_CONCEPTS:
                base += 1.5
                reasons.append(f"Light/cooling warm-day pick ({round(weather.temp_c)}°C)")
            elif weather.temp_c <= 22.0 and d.concept_id in _RAIN_COMFORT_CONCEPTS:
                base += 1.0
                reasons.append(f"Comfort pick for cooler weather ({round(weather.temp_c)}°C)")
        return -base, SuggestionDishOut(dish=d, why_suggested=" • ".join(reasons))

    ranked = sorted((_score_and_explain(d) for d in eligible_dishes), key=lambda pair: (pair[0], pair[1].dish.price))
    suggestions = [item for _, item in ranked[:9]]

    return SuggestionsResponse(
        meal_period=meal_period,
        meal_period_label=meal_label,
        ist_time=ist_str,
        city=profile.city,
        weather_opted_out=opted_out,
        weather=weather,
        weather_unavailable_reason=unavail_reason,
        suggestions=suggestions,
        disclaimer=(
            "Suggestions only rank dishes that already satisfy your profile diet, allergens, budget, and open-restaurant rules. "
            "No soup concepts exist in the dataset."
        ),
    )


async def set_suggestions_opt_out(
    db: AsyncSession,
    profile: Profile,
    opt_out: bool,
) -> dict[str, bool]:
    profile.suggestions_opt_out = opt_out
    await db.commit()
    return {"suggestions_opt_out": profile.suggestions_opt_out}
