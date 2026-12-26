"""Haversine distance, ETA calculation, and city-centre coordinate fallback."""

from __future__ import annotations

import math

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError
from app.models.catalogue import Restaurant

SUPPORTED_CITIES_SORTED = ("Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune")


def haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance in kilometres between two coordinates."""
    p1 = math.radians(lat1)
    p2 = math.radians(lat2)
    dp = p2 - p1
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 12742.0 * math.asin(min(1.0, math.sqrt(a)))


def calculate_eta_minutes(
    prep_minutes: int,
    user_lat: float,
    user_lng: float,
    rest_lat: float,
    rest_lng: float,
    *,
    speed_kmh: float = 20.0,
) -> int:
    """Deterministic ETA = prep_minutes + ceil(travel_minutes)."""
    distance_km = haversine_km(user_lat, user_lng, rest_lat, rest_lng)
    travel_minutes = math.ceil((distance_km / max(1.0, speed_kmh)) * 60.0)
    return int(prep_minutes) + travel_minutes


async def resolve_city_center(
    db: AsyncSession,
    raw_city: str,
) -> tuple[str, float, float]:
    """Resolve city case-insensitively to canonical name + mean restaurant coordinates."""
    cleaned = raw_city.strip()
    row = (
        await db.execute(
            select(
                Restaurant.city,
                func.avg(Restaurant.lat).label("lat"),
                func.avg(Restaurant.lng).label("lng"),
            )
            .where(func.lower(Restaurant.city) == cleaned.lower())
            .group_by(Restaurant.city)
        )
    ).first()

    if row is None:
        raise AppError(
            422,
            "UNSUPPORTED_CITY",
            f"Unsupported city '{raw_city}'. Supported cities: {', '.join(SUPPORTED_CITIES_SORTED)}.",
            field="city",
            suggestion=f"Choose one of: {', '.join(SUPPORTED_CITIES_SORTED)}.",
            details={"supported_cities": list(SUPPORTED_CITIES_SORTED)},
        )
    return str(row.city), float(row.lat), float(row.lng)
