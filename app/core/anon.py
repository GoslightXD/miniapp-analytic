from __future__ import annotations

import hashlib
from fastapi import Request

from app.core.config import settings


def make_author_key(request: Request, app_id: int) -> str:
    ip = request.client.host if request.client else "unknown"
    ua = request.headers.get("user-agent", "unknown")
    raw = f"{ip}|{ua}|{app_id}|{settings.ANON_SALT}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()
