"""Oturum uçları: /api/v1/auth/..."""

from __future__ import annotations

import asyncio
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from mihenk.api.deps import AppState, User, get_state
from mihenk.auth import COOKIE_NAME, issue_session
from mihenk.core.passwords import DUMMY_HASH, verify_password

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])
State = Annotated[AppState, Depends(get_state)]


class LoginBody(BaseModel):
    email: str = Field(min_length=3, max_length=254)
    password: str = Field(min_length=1, max_length=256)


async def _authenticate(body: LoginBody, request: Request, state: AppState) -> tuple[str, str]:
    if not state.settings.auth_enabled or state.repo is None:
        raise HTTPException(400, "Oturum açma bu sunucuda kapalı.")
    ip = request.client.host if request.client else "?"
    state.throttle.check(body.email, ip)
    row = await asyncio.to_thread(state.repo.get_user_by_email, body.email)
    # Kullanıcı yoksa da aynı maliyette doğrulama yap: e-postanın varlığı sızmasın.
    ok = await asyncio.to_thread(
        verify_password, body.password, row.password_hash if row else DUMMY_HASH
    )
    if row is None or not ok:
        state.throttle.fail(body.email, ip)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "E-posta veya parola hatalı.")
    state.throttle.reset(body.email, ip)
    token = issue_session(state.settings.secret_key, row.id, state.settings.session_ttl_seconds)
    return token, row.email


@router.post("/login")
async def login(
    body: LoginBody, request: Request, response: Response, state: State
) -> dict[str, Any]:
    """Panel için: oturumu HttpOnly çerez olarak verir (belirteç gövdede dönmez)."""
    token, email = await _authenticate(body, request, state)
    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=state.settings.session_ttl_seconds,
        httponly=True,
        secure=state.settings.cookie_secure,
        samesite="strict",
        path="/",
    )
    return {"email": email}


@router.post("/token")
async def api_token(body: LoginBody, request: Request, state: State) -> dict[str, Any]:
    """CLI ve CI için: aynı kimlik bilgileriyle Bearer belirteci döndürür."""
    token, email = await _authenticate(body, request, state)
    return {
        "token": token,
        "token_type": "bearer",
        "expires_in": state.settings.session_ttl_seconds,
        "email": email,
    }


@router.post("/logout")
async def logout(response: Response) -> dict[str, bool]:
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"ok": True}


@router.get("/me")
async def me(user: User, state: State) -> dict[str, Any]:
    return {"email": user.email, "auth_enabled": state.settings.auth_enabled}
