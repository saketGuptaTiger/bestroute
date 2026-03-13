from __future__ import annotations

import os
from typing import Any

import requests


DEFAULT_TIMEOUT_S = float(os.getenv("HTTP_TIMEOUT_S", "10"))
DEFAULT_UA = os.getenv(
    "HTTP_USER_AGENT",
    "fuelplanner-assessment/1.0 (contact: local-dev@example.invalid)",
)


def get_json(url: str, *, params: dict[str, Any] | None = None, timeout_s: float | None = None) -> dict[str, Any]:
    headers = {"User-Agent": DEFAULT_UA}
    resp = requests.get(url, params=params, headers=headers, timeout=timeout_s or DEFAULT_TIMEOUT_S)
    resp.raise_for_status()
    return resp.json()

