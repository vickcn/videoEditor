from __future__ import annotations

import os
from typing import Any

import httpx

API_BASE = os.environ.get("AAE_API_BASE", "http://127.0.0.1:8010")


def api_get(path: str) -> dict[str, Any]:
    r = httpx.get(f"{API_BASE}{path}", timeout=60)
    r.raise_for_status()
    return r.json()


def api_post(path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    r = httpx.post(f"{API_BASE}{path}", json=payload or {}, timeout=600)
    r.raise_for_status()
    return r.json()
