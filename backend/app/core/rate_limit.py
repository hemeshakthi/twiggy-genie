"""PostgreSQL-backed sliding-bucket rate limiter (safe across serverless invocations)."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import Request
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import AppError


def client_ip(request: Request) -> str:
    """Extract client IP safely from direct connection or X-Forwarded-For."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def enforce_rate_limit(
    db: AsyncSession,
    *,
    scope: str,
    subject: str,
    limit: int,
    window_seconds: int = 60,
) -> None:
    """Atomically increment per-window counter in Postgres and raise 429 if exceeded."""
    if limit <= 0:
        return

    now = datetime.now(timezone.utc)
    epoch = int(now.timestamp())
    bucket_epoch = epoch - (epoch % window_seconds)
    window_start = datetime.fromtimestamp(bucket_epoch, tz=timezone.utc)

    count = (
        await db.execute(
            text(
                """
                INSERT INTO rate_limit_buckets (scope, subject, window_start, count)
                VALUES (:scope, :subject, :window_start, 1)
                ON CONFLICT (scope, subject, window_start)
                DO UPDATE SET count = rate_limit_buckets.count + 1
                RETURNING count
                """
            ),
            {"scope": scope, "subject": subject, "window_start": window_start},
        )
    ).scalar_one()
    await db.commit()

    if count > limit:
        retry_after = max(1, (bucket_epoch + window_seconds) - epoch)
        raise AppError(
            429,
            "RATE_LIMITED",
            f"Too many requests for {scope}. Please retry in {retry_after} seconds.",
            suggestion=f"Wait {retry_after} seconds before retrying.",
            headers={"Retry-After": str(retry_after)},
        )
