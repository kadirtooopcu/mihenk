"""Denemeye özel, HMAC imzalı ve süreli belirteçler.

Biçim: base64url(json_payload) + "." + base64url(hmac_sha256(payload))
Harici bağımlılık gerektirmez; JWT'nin yalnızca ihtiyaç duyduğumuz küçük alt kümesidir.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass


class TokenError(Exception):
    """Belirteç geçersiz veya süresi dolmuş."""


@dataclass(frozen=True)
class TokenClaims:
    attempt_id: str
    expires_at: int


def _b64e(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64d(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def _sign(secret: str, payload: bytes) -> bytes:
    return hmac.new(secret.encode("utf-8"), payload, hashlib.sha256).digest()


def issue_token(secret: str, attempt_id: str, ttl_seconds: int, now: float | None = None) -> str:
    now = time.time() if now is None else now
    payload = json.dumps(
        {"aid": attempt_id, "exp": int(now) + ttl_seconds}, separators=(",", ":")
    ).encode("utf-8")
    return f"{_b64e(payload)}.{_b64e(_sign(secret, payload))}"


def verify_token(secret: str, token: str, now: float | None = None) -> TokenClaims:
    now = time.time() if now is None else now
    try:
        payload_b64, sig_b64 = token.split(".", 1)
        payload = _b64d(payload_b64)
        signature = _b64d(sig_b64)
    except (ValueError, TypeError) as exc:
        raise TokenError("biçim hatalı") from exc

    if not hmac.compare_digest(signature, _sign(secret, payload)):
        raise TokenError("imza geçersiz")

    try:
        data = json.loads(payload)
        claims = TokenClaims(attempt_id=str(data["aid"]), expires_at=int(data["exp"]))
    except (ValueError, KeyError, TypeError) as exc:
        raise TokenError("içerik hatalı") from exc

    if claims.expires_at < now:
        raise TokenError("süresi dolmuş")
    return claims
