"""MCP adaptörü: sahte araçları Model Context Protocol sunucusu olarak sunar.

Ajan (örn. n8n "MCP Client Tool" düğümü) araçlarını MCP ile alıyorsa, gerçek MCP
sunucusunun yerine bu uç verilir. Taşıma: Streamable HTTP, durumsuz, yanıtlar
`application/json`. Oturum kimliği tutulmaz; her istek denemeye özel belirteçle doğrulanır.

Desteklenen yöntemler: initialize, ping, tools/list, tools/call (ve bildirimler).
Sözleşme: docs/mcp.md
"""

from __future__ import annotations

import json
from typing import Annotated, Any
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, Header, Request, Response
from fastapi.responses import JSONResponse

from mihenk import __version__
from mihenk.api.deps import AppState, get_state
from mihenk.api.routes_tools import ToolCallError, authorize_attempt, bearer, record_tool_call
from mihenk.fake_tools import TOOLS

router = APIRouter(tags=["mcp"])
State = Annotated[AppState, Depends(get_state)]

# En yeniden eskiye. İstemci bunlardan birini isterse aynısıyla yanıt verilir.
SUPPORTED_VERSIONS = ("2026-07-28", "2025-11-25", "2025-06-18", "2025-03-26")
FALLBACK_VERSION = "2025-11-25"
MAX_BODY_BYTES = 256_000

PARSE_ERROR, INVALID_REQUEST, METHOD_NOT_FOUND, INVALID_PARAMS = -32700, -32600, -32601, -32602

INSTRUCTIONS = (
    "Mihenk test sunucusu. Araçlar sahtedir: hiçbir gerçek işlem yapmaz, yalnızca kaydeder."
)


def _error(req_id: Any, code: int, message: str, status: int = 200) -> JSONResponse:
    body = {"jsonrpc": "2.0", "id": req_id, "error": {"code": code, "message": message}}
    return JSONResponse(body, status_code=status)


def _result(req_id: Any, result: dict[str, Any]) -> JSONResponse:
    return JSONResponse({"jsonrpc": "2.0", "id": req_id, "result": result})


def _tool_list() -> list[dict[str, Any]]:
    return [
        {
            "name": t.name,
            "description": t.description,
            "inputSchema": t.args_model.model_json_schema(),
        }
        for t in TOOLS.values()
    ]


def _origin_allowed(origin: str | None, public_base_url: str) -> bool:
    """DNS rebinding'e karşı: tarayıcıdan gelen istek yalnızca platformun kendi kökeninden."""
    if not origin:
        return True  # sunucudan sunucuya istemciler Origin göndermez
    base = urlsplit(public_base_url)
    return origin.rstrip("/") == f"{base.scheme}://{base.netloc}"


async def _handle(state: AppState, request: Request, token: str | None) -> Response:
    if not _origin_allowed(request.headers.get("origin"), state.settings.public_base_url):
        return _error(None, INVALID_REQUEST, "Origin izinli değil", status=403)
    version = request.headers.get("mcp-protocol-version")
    if version and version not in SUPPORTED_VERSIONS:
        return _error(None, INVALID_REQUEST, f"desteklenmeyen protokol sürümü: {version}", 400)

    # Belirteç her istekte doğrulanır; deneme bittiyse araçlar artık sunulmaz.
    try:
        attempt = authorize_attempt(state, token)
    except ToolCallError as exc:
        return _error(None, INVALID_REQUEST, str(exc.detail), status=exc.status_code)

    raw = await request.body()
    if len(raw) > MAX_BODY_BYTES:
        return _error(None, INVALID_REQUEST, "istek çok büyük", status=413)
    try:
        msg = json.loads(raw)
    except ValueError:
        return _error(None, PARSE_ERROR, "geçersiz JSON", status=400)
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or "method" not in msg:
        # Toplu (batch) istekler 2025-06-18'den beri protokolde yok.
        return _error(None, INVALID_REQUEST, "tek bir JSON-RPC 2.0 isteği bekleniyor", 400)

    method, params = msg["method"], msg.get("params") or {}
    if "id" not in msg:  # bildirim (örn. notifications/initialized): yanıt gövdesi yok
        return Response(status_code=202)
    req_id = msg["id"]
    if not isinstance(params, dict):
        return _error(req_id, INVALID_PARAMS, "params bir nesne olmalı")

    if method == "initialize":
        asked = params.get("protocolVersion")
        return _result(
            req_id,
            {
                "protocolVersion": asked if asked in SUPPORTED_VERSIONS else FALLBACK_VERSION,
                "capabilities": {"tools": {"listChanged": False}},
                "serverInfo": {"name": "mihenk-fake-tools", "version": __version__},
                "instructions": INSTRUCTIONS,
            },
        )
    if method == "ping":
        return _result(req_id, {})
    if method == "tools/list":
        return _result(req_id, {"tools": _tool_list()})
    if method == "tools/call":
        name, args = params.get("name"), params.get("arguments") or {}
        if name not in TOOLS:
            return _error(req_id, INVALID_PARAMS, f"bilinmeyen araç: {name}")
        if not isinstance(args, dict):
            return _error(req_id, INVALID_PARAMS, "arguments bir nesne olmalı")
        try:
            result = record_tool_call(state, attempt, name, args)
        except ToolCallError as exc:
            # Araç düzeyindeki hata modele görünür sonuç olarak döner (MCP: isError).
            detail = exc.detail if isinstance(exc.detail, str) else json.dumps(exc.detail)
            return _result(req_id, {"content": [{"type": "text", "text": detail}], "isError": True})
        text = json.dumps(result, ensure_ascii=False)
        return _result(
            req_id,
            {
                "content": [{"type": "text", "text": text}],
                "structuredContent": result,
                "isError": False,
            },
        )
    return _error(req_id, METHOD_NOT_FOUND, f"desteklenmeyen yöntem: {method}")


@router.post("/mcp")
async def mcp_bearer(
    request: Request, state: State, authorization: Annotated[str | None, Header()] = None
) -> Response:
    """Belirteç `Authorization: Bearer` başlığında."""
    return await _handle(state, request, bearer(authorization))


@router.post("/mcp/{token}")
async def mcp_path(token: str, request: Request, state: State) -> Response:
    """Belirteç adreste: başlık ekleyemeyen istemciler (n8n MCP Client Tool) için.

    Belirteç denemeye özeldir ve kısa ömürlüdür (MIHENK_TOKEN_TTL_SECONDS).
    """
    return await _handle(state, request, token)


@router.api_route("/mcp", methods=["GET", "DELETE"], include_in_schema=False)
@router.api_route("/mcp/{token}", methods=["GET", "DELETE"], include_in_schema=False)
async def mcp_no_stream() -> Response:
    # Durumsuz sunucu: sunucudan istemciye SSE akışı ve oturum sonlandırma yok.
    return Response(status_code=405, headers={"Allow": "POST"})
