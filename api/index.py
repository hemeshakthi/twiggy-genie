"""Vercel Python serverless ASGI entrypoint wrapping Twiggy Genie FastAPI + MCP."""

from __future__ import annotations

import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode

_ROOT = Path(__file__).resolve().parents[1]
_BACKEND = _ROOT / "backend"
if str(_BACKEND) not in sys.path:
    sys.path.insert(0, str(_BACKEND))

from app.main import create_app  # noqa: E402


class VercelRewritePathMiddleware:
    """Restore original request path when Vercel rewrites `/api/*`, `/mcp*`, `/health/*` to `/api/index.py`."""

    def __init__(self, asgi_app) -> None:
        self.app = asgi_app

    async def __call__(self, scope, receive, send) -> None:
        if scope.get("type") in ("http", "websocket"):
            raw_qs = scope.get("query_string") or b""
            restored_path: str | None = None
            if raw_qs:
                pairs = parse_qsl(raw_qs.decode("latin1"), keep_blank_values=True)
                kept: list[tuple[str, str]] = []
                for key, val in pairs:
                    if key == "__vercel_path" and val:
                        restored_path = val
                    else:
                        kept.append((key, val))
                if restored_path is not None:
                    scope = dict(scope)
                    scope["query_string"] = urlencode(kept).encode("ascii")

            if restored_path is None and str(scope.get("path", "")).startswith("/api/index.py"):
                headers = dict(scope.get("headers") or [])
                hdr = headers.get(b"x-matched-path") or headers.get(b"x-vercel-original-path")
                if hdr:
                    cand = hdr.decode("latin1").split("?", 1)[0]
                    if cand and not cand.startswith("/api/index.py"):
                        restored_path = cand
                        scope = dict(scope)

            if restored_path is not None:
                if not restored_path.startswith("/"):
                    restored_path = "/" + restored_path
                scope["path"] = restored_path
                scope["raw_path"] = restored_path.encode("utf-8")

        await self.app(scope, receive, send)


app = create_app()
app.add_middleware(VercelRewritePathMiddleware)
