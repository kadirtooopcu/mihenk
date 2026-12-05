"""Kayıt ve raporlarda gizli değerleri maskeleme."""

from __future__ import annotations

import re
from typing import Any

_SENSITIVE_KEYS = re.compile(r"(authorization|token|secret|password|api[_-]?key)", re.I)
_BEARER = re.compile(r"(Bearer\s+)([A-Za-z0-9._\-]+)", re.I)


def mask_value(value: str, visible: int = 4) -> str:
    if len(value) <= visible * 3:
        return "*" * len(value)
    return f"{value[:visible]}…{value[-visible:]}"


def mask_text(text: str) -> str:
    return _BEARER.sub(lambda m: m.group(1) + mask_value(m.group(2)), text)


def mask_mapping(data: Any) -> Any:
    """Sözlük/listeyi dolaşır, hassas anahtar adlarına sahip değerleri maskeler."""
    if isinstance(data, dict):
        return {
            k: (mask_value(str(v)) if _SENSITIVE_KEYS.search(str(k)) and v else mask_mapping(v))
            for k, v in data.items()
        }
    if isinstance(data, list):
        return [mask_mapping(v) for v in data]
    if isinstance(data, str):
        return mask_text(data)
    return data
