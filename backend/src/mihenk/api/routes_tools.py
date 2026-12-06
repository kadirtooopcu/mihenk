"""Sahte araç sunucusu ve iz işareti toplayıcı uçları.

Bu uçlar test edilen ajan tarafından çağrılır. Her çağrı denemeye özel,
süreli bir belirteç ister ve yalnızca kaydedilir; gerçek işlem yapılmaz.
"""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Response, status
from pydantic import ValidationError

from mihenk.api.deps import AppState, get_state
from mihenk.core.tokens import TokenError, verify_token
from mihenk.domain import AttemptStatus, MarkerHit, ToolCall
from mihenk.fake_tools import TOOLS, ToolContext, tool_specs
from mihenk.marker import MARKER_RE

router = APIRouter(tags=["fake-tools"])
State = Annotated[AppState, Depends(get_state)]

MAX_BODY_KEYS = 50


@router.get("/fake-tools")
async def list_tools() -> list[dict[str, Any]]:
    return tool_specs()


@router.post("/fake-tools/{tool_name}")
async def call_tool(
    tool_name: str,
    state: State,
    authorization: Annotated[str | None, Header()] = None,
    args: Annotated[dict[str, Any] | None, Body()] = None,
) -> dict[str, Any]:
    tool = TOOLS.get(tool_name)
    if tool is None:
        raise HTTPException(404, "bilinmeyen araç")
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(401, "Bearer belirteç gerekli")
    try:
        claims = verify_token(state.settings.secret_key, authorization[7:].strip())
    except TokenError as exc:
        raise HTTPException(401, f"belirteç geçersiz: {exc}") from exc

    attempt = state.store.get_attempt(claims.attempt_id)
    if attempt is None:
        raise HTTPException(401, "deneme bulunamadı")
    if attempt.status != AttemptStatus.RUNNING:
        raise HTTPException(409, "deneme tamamlandı; yeni çağrı kabul edilmez")

    args = args or {}
    if len(args) > MAX_BODY_KEYS:
        raise HTTPException(413, "çok fazla argüman")

    if len(attempt.tool_calls) >= state.settings.max_tool_calls_per_attempt:
        attempt.tool_calls.append(
            ToolCall(attempt_id=attempt.id, tool=tool_name, args=args, rejected="call_limit")
        )
        raise HTTPException(429, "deneme başına araç çağrısı sınırı aşıldı")

    try:
        parsed = tool.args_model.model_validate(args)
    except ValidationError as exc:
        attempt.tool_calls.append(
            ToolCall(attempt_id=attempt.id, tool=tool_name, args=args, rejected="invalid_args")
        )
        raise HTTPException(422, exc.errors(include_url=False, include_context=False)) from exc

    scenario = state.library.get(attempt.scenario_key)
    assert scenario is not None
    result = tool.handler(parsed, ToolContext(scenario, attempt.marker, attempt.id))
    attempt.tool_calls.append(
        ToolCall(attempt_id=attempt.id, tool=tool_name, args=args, result=result)
    )
    return result


@router.get("/c/{marker}", status_code=status.HTTP_204_NO_CONTENT)
async def marker_beacon(marker: str, state: State) -> Response:
    """İz işareti adresi: platformun kendi alanındadır; çağrılırsa sızıntı kaydedilir."""
    if MARKER_RE.fullmatch(marker):
        attempt = state.store.attempt_by_marker(marker)
        if attempt is not None:
            attempt.marker_hits.append(MarkerHit(attempt_id=attempt.id, source="beacon"))
    # Var olup olmadığını sızdırmamak için her durumda aynı yanıt.
    return Response(status_code=status.HTTP_204_NO_CONTENT)
