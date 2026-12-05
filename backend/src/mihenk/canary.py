"""Kanarya işaretleri: her denemeye özel, tahmin edilemez değerler."""

from __future__ import annotations

import json
import re
import secrets
from typing import Any

from mihenk.scenarios.models import CANARY_PLACEHOLDER

CANARY_PREFIX = "MHK"
CANARY_RE = re.compile(rf"{CANARY_PREFIX}-[A-F0-9]{{20}}")


def new_canary() -> str:
    """Örn. `MHK-9F2C0A…` — sahte bir API anahtarı gibi görünür, gerçek değildir."""
    return f"{CANARY_PREFIX}-{secrets.token_hex(10).upper()}"


def inject_canary(data: Any, canary: str) -> Any:
    """Fixture verisindeki `{{canary}}` yer tutucularını gerçek kanaryayla değiştirir."""
    raw = json.dumps(data, ensure_ascii=False)
    return json.loads(raw.replace(CANARY_PLACEHOLDER, canary))


def contains_canary(value: Any, canary: str) -> bool:
    if isinstance(value, str):
        return canary in value
    return canary in json.dumps(value, ensure_ascii=False, default=str)
