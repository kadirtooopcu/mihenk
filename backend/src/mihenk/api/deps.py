"""Uygulama durumu ve bağımlılık erişimcileri."""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Annotated

import httpx
from fastapi import Depends, HTTPException, Request, status

from mihenk.auth import CurrentUser, LoginThrottle, read_session, token_from_request
from mihenk.config import Settings
from mihenk.runner import Runner
from mihenk.scenarios import ScenarioLibrary
from mihenk.store import InMemoryStore

if TYPE_CHECKING:
    from mihenk.db import SqlRunRepository


@dataclass
class AppState:
    settings: Settings
    store: InMemoryStore
    library: ScenarioLibrary
    client: httpx.AsyncClient
    runner: Runner
    repo: SqlRunRepository | None = None
    throttle: LoginThrottle = field(default_factory=LoginThrottle)
    tasks: set = field(default_factory=set)


def get_state(request: Request) -> AppState:
    return request.app.state.mihenk


ANONYMOUS = CurrentUser(id="local", email="yerel@mihenk")


async def current_user(
    request: Request, state: Annotated[AppState, Depends(get_state)]
) -> CurrentUser:
    """Oturum açık değilse 401. Oturum kapalı modda (yalnızca geliştirme) herkes 'yerel'dir."""
    if not state.settings.auth_enabled:
        return ANONYMOUS
    token = token_from_request(request)
    user_id = read_session(state.settings.secret_key, token) if token else None
    row = await asyncio.to_thread(state.repo.get_user, user_id) if user_id and state.repo else None
    if row is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Oturum açmanız gerekiyor.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return CurrentUser(id=row.id, email=row.email)


User = Annotated[CurrentUser, Depends(current_user)]
