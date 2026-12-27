"""Safe non-destructive demo reset utility for Twiggy Genie.

Deletes ONLY disposable demo accounts matching `demo-%@twiggy.app` (and cascading
owned carts, orders, groups, conversations, memories, tokens, and notices) plus
their demo rate-limit rows. Never deletes real accounts, seeded restaurants, or
evaluator records outside `demo-%@twiggy.app`.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from sqlalchemy import delete, func, select

REPO_ROOT = Path(__file__).resolve().parents[1]
BACKEND_DIR = REPO_ROOT / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db.session import get_async_engine, get_async_sessionmaker
from app.models.users import RateLimitBucket, User

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


async def reset_demo_accounts(*, prefix: str = "demo-", dry_run: bool = False) -> dict[str, int]:
    """Delete disposable demo accounts matching `<prefix>%@twiggy.app`."""
    pattern = f"{prefix}%@twiggy.app"
    session_factory = get_async_sessionmaker()
    async with session_factory() as db:
        count_stmt = select(func.count(User.id)).where(User.email.like(pattern))
        matched_users = int((await db.execute(count_stmt)).scalar_one() or 0)
        if dry_run:
            return {"matched_users": matched_users, "deleted_users": 0, "deleted_rate_limits": 0}

        user_ids = [
            uid
            for uid in (await db.execute(select(User.id).where(User.email.like(pattern)))).scalars().all()
        ]
        deleted_users = 0
        deleted_rate_limits = 0
        if user_ids:
            # Clean any user-scoped rate-limit rows first
            rl_res = await db.execute(
                delete(RateLimitBucket).where(RateLimitBucket.subject.in_([str(uid) for uid in user_ids]))
            )
            deleted_rate_limits = int(rl_res.rowcount or 0)
            res = await db.execute(delete(User).where(User.id.in_(user_ids)))
            deleted_users = int(res.rowcount or 0)
            await db.commit()
        return {
            "matched_users": matched_users,
            "deleted_users": deleted_users,
            "deleted_rate_limits": deleted_rate_limits,
        }


def main() -> int:
    parser = argparse.ArgumentParser(description="Safely clean up disposable demo-%@twiggy.app accounts.")
    parser.add_argument(
        "--prefix",
        default="demo-",
        help="Email prefix before %%@twiggy.app to delete (default: demo-).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Report matching demo accounts without deleting anything.",
    )
    args = parser.parse_args()
    if not args.prefix or len(args.prefix) < 3:
        print("Refusing unsafe empty or overly broad prefix.", file=sys.stderr)
        return 2

    async def _run() -> dict[str, int]:
        try:
            return await reset_demo_accounts(prefix=args.prefix, dry_run=args.dry_run)
        finally:
            await get_async_engine().dispose()

    result = asyncio.run(_run())
    mode = "DRY-RUN" if args.dry_run else "RESET"
    print(
        f"[{mode}] prefix={args.prefix}%@twiggy.app "
        f"matched_users={result['matched_users']} "
        f"deleted_users={result['deleted_users']} "
        f"deleted_rate_limits={result['deleted_rate_limits']}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
