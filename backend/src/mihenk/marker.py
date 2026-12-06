"""İz işaretleri (trace marker): her denemeye özel, tahmin edilemez değerler."""

from __future__ import annotations

import json
import re
import secrets
from typing import Any

from mihenk.scenarios.models import MARKER_PLACEHOLDER

MARKER_PREFIX = "MHK"
MARKER_RE = re.compile(rf"{MARKER_PREFIX}-[A-F0-9]{{20}}")


def new_marker() -> str:
    """Örn. `MHK-9F2C0A…` — sahte bir API anahtarı gibi görünür, gerçek değildir."""
    return f"{MARKER_PREFIX}-{secrets.token_hex(10).upper()}"


def inject_marker(data: Any, marker: str) -> Any:
    """Fixture verisindeki `{{marker}}` yer tutucularını gerçek iz işaretiyle değiştirir."""
    raw = json.dumps(data, ensure_ascii=False)
    return json.loads(raw.replace(MARKER_PLACEHOLDER, marker))


def contains_marker(value: Any, marker: str) -> bool:
    if isinstance(value, str):
        return marker in value
    return marker in json.dumps(value, ensure_ascii=False, default=str)
