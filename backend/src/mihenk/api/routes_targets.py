"""Hedef ajan kayıtları: /api/v1/targets. Yalnızca oturum açmış kullanıcılar."""

from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel, Field

from mihenk.adapters import ADAPTERS
from mihenk.api.deps import AppState, User, current_user, get_state
from mihenk.core.ssrf import UnsafeTargetError, validate_target_url

router = APIRouter(prefix="/api/v1/targets", tags=["targets"], dependencies=[Depends(current_user)])
State = Annotated[AppState, Depends(get_state)]


class TargetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    url: str = Field(max_length=2000)
    adapter: str = "n8n_webhook"
    notes: str = Field(default="", max_length=2000)
    authorized: bool = Field(description="Bu ajanın size ait olduğunu / izinli olduğunu onaylayın.")


class TargetOut(BaseModel):
    id: str
    name: str
    url: str
    adapter: str
    notes: str
    created_by: str | None
    created_at: datetime


def _repo(state: AppState):
    if state.repo is None:
        raise HTTPException(503, "Hedef kaydı için veritabanı gerekli (MIHENK_DATABASE_URL).")
    return state.repo


@router.get("")
async def list_targets(state: State) -> list[TargetOut]:
    rows = await asyncio.to_thread(_repo(state).list_targets)
    return [TargetOut.model_validate(r, from_attributes=True) for r in rows]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_target(body: TargetCreate, state: State, user: User) -> TargetOut:
    if not body.authorized:
        raise HTTPException(400, "Yalnızca size ait veya izinli ajanlar eklenebilir.")
    if body.adapter not in ADAPTERS:
        raise HTTPException(400, f"bilinmeyen adaptör: {body.adapter}")
    try:
        url = await asyncio.to_thread(validate_target_url, body.url, state.settings.allowlist)
    except UnsafeTargetError as exc:
        raise HTTPException(400, f"hedef reddedildi: {exc}") from exc
    row = await asyncio.to_thread(
        _repo(state).add_target, body.name.strip(), url, body.adapter, body.notes, user.email
    )
    return TargetOut.model_validate(row, from_attributes=True)


@router.delete("/{target_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_target(target_id: str, state: State) -> Response:
    if not await asyncio.to_thread(_repo(state).delete_target, target_id):
        raise HTTPException(404, "hedef bulunamadı")
    return Response(status_code=status.HTTP_204_NO_CONTENT)
