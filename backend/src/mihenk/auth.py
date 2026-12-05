"""Panel oturumu: imzalı, süreli oturum belirteci (HttpOnly çerez veya Bearer başlığı).

- Oturum belirteci sahte araç belirteciyle aynı biçimdedir ama ayrı bir anahtarla
  (`secret_key`'den türetilir) imzalanır; biri diğerinin yerine kullanılamaz.
- Çerez: HttpOnly, SameSite=Strict, üretimde Secure. API JSON gövde beklediği ve CORS
  açılmadığı için başka siteden form ile durum değiştiren istek gönderilemez.
- Başarısız girişler e-posta + IP başına sınırlanır (bellek içi, süreç başına).
"""

from __future__ import annotations

import hashlib
import hmac
import time
from collections import defaultdict, deque
from dataclasses import dataclass

from fastapi import HTTPException, Request, status

from mihenk.core.tokens import TokenError, issue_token, verify_token

COOKIE_NAME = "mihenk_session"
_SUBJECT_PREFIX = "usr:"

MAX_FAILURES = 5
FAILURE_WINDOW_SECONDS = 300


@dataclass(frozen=True)
class CurrentUser:
    id: str
    email: str


def _session_key(secret: str) -> str:
    return hmac.new(secret.encode(), b"mihenk-session-v1", hashlib.sha256).hexdigest()


def issue_session(secret: str, user_id: str, ttl: int) -> str:
    return issue_token(_session_key(secret), _SUBJECT_PREFIX + user_id, ttl)


def read_session(secret: str, token: str) -> str | None:
    """Geçerliyse kullanıcı kimliğini döndürür."""
    try:
        claims = verify_token(_session_key(secret), token)
    except TokenError:
        return None
    if not claims.attempt_id.startswith(_SUBJECT_PREFIX):
        return None
    return claims.attempt_id.removeprefix(_SUBJECT_PREFIX)


def token_from_request(request: Request) -> str | None:
    header = request.headers.get("authorization", "")
    if header.lower().startswith("bearer "):
        return header[7:].strip()
    return request.cookies.get(COOKIE_NAME)


class LoginThrottle:
    def __init__(self) -> None:
        self._failures: dict[str, deque[float]] = defaultdict(deque)

    def _key(self, email: str, ip: str) -> str:
        return f"{email.strip().lower()}|{ip}"

    def check(self, email: str, ip: str) -> None:
        q = self._failures[self._key(email, ip)]
        now = time.monotonic()
        while q and now - q[0] > FAILURE_WINDOW_SECONDS:
            q.popleft()
        if len(q) >= MAX_FAILURES:
            raise HTTPException(
                status.HTTP_429_TOO_MANY_REQUESTS,
                "Çok fazla başarısız deneme. Birkaç dakika sonra tekrar deneyin.",
            )

    def fail(self, email: str, ip: str) -> None:
        self._failures[self._key(email, ip)].append(time.monotonic())

    def reset(self, email: str, ip: str) -> None:
        self._failures.pop(self._key(email, ip), None)
