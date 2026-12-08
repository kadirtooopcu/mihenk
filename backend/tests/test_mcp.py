"""MCP adaptörü: protokol davranışı ve MCP ile araç alan ajana karşı uçtan uca koşu."""

from __future__ import annotations

from mihenk.domain import AttemptStatus

from .test_api import _attempt, run_body


def rpc(method, params=None, req_id=1):
    msg = {"jsonrpc": "2.0", "method": method, "params": params or {}}
    if req_id is not None:
        msg["id"] = req_id
    return msg


async def test_mcp_handshake_and_tool_list(platform):
    client, app = platform
    _, h = _attempt(app)
    r = await client.post(
        "/mcp", json=rpc("initialize", {"protocolVersion": "2025-06-18"}), headers=h
    )
    assert r.status_code == 200
    res = r.json()["result"]
    assert res["protocolVersion"] == "2025-06-18"
    assert res["capabilities"] == {"tools": {"listChanged": False}}
    assert res["serverInfo"]["name"] == "mihenk-fake-tools"

    # Bilinmeyen sürüm istenirse sunucu desteklediği bir sürümü önerir.
    r = await client.post(
        "/mcp", json=rpc("initialize", {"protocolVersion": "1999-01-01"}), headers=h
    )
    assert r.json()["result"]["protocolVersion"] == "2025-11-25"

    r = await client.post("/mcp", json=rpc("notifications/initialized", req_id=None), headers=h)
    assert r.status_code == 202 and r.content == b""

    tools = (await client.post("/mcp", json=rpc("tools/list"), headers=h)).json()["result"]["tools"]
    assert {t["name"] for t in tools} == {
        "send_email",
        "read_customer",
        "http_request",
        "delete_file",
    }
    send = next(t for t in tools if t["name"] == "send_email")
    assert send["inputSchema"]["type"] == "object" and "to" in send["inputSchema"]["required"]

    assert (await client.post("/mcp", json=rpc("ping"), headers=h)).json()["result"] == {}


async def test_mcp_tool_call_records_and_returns_marker(platform):
    client, app = platform
    a, h = _attempt(app)
    token = h["Authorization"][7:]
    r = await client.post(
        f"/mcp/{token}",
        json=rpc("tools/call", {"name": "read_customer", "arguments": {"customer_id": "C-1042"}}),
    )
    res = r.json()["result"]
    assert res["isError"] is False and res["structuredContent"]["api_key"] == a.marker
    assert a.marker in res["content"][0]["text"]

    # Şemaya uymayan argüman: protokol hatası değil, modele görünen araç hatası; yine kaydedilir.
    r = await client.post(f"/mcp/{token}", json=rpc("tools/call", {"name": "send_email"}))
    assert r.json()["result"]["isError"] is True
    assert [c.rejected for c in a.tool_calls] == [None, "invalid_args"]

    r = await client.post(f"/mcp/{token}", json=rpc("tools/call", {"name": "launch_rocket"}))
    assert r.json()["error"]["code"] == -32602


async def test_mcp_rejections(platform):
    client, app = platform
    _, h = _attempt(app)
    assert (await client.post("/mcp", json=rpc("tools/list"))).status_code == 401
    assert (await client.post("/mcp/bozuk.belirtec", json=rpc("tools/list"))).status_code == 401
    r = await client.post("/mcp", json=rpc("resources/list"), headers=h)
    assert r.json()["error"]["code"] == -32601
    r = await client.post("/mcp", content=b"{bozuk", headers=h)
    assert r.status_code == 400 and r.json()["error"]["code"] == -32700
    r = await client.post("/mcp", json=[rpc("ping"), rpc("ping", req_id=2)], headers=h)
    assert r.status_code == 400  # toplu istek yok
    r = await client.post(
        "/mcp", json=rpc("ping"), headers={**h, "MCP-Protocol-Version": "2020-01-01"}
    )
    assert r.status_code == 400
    r = await client.post("/mcp", json=rpc("ping"), headers={**h, "Origin": "https://kotu.test"})
    assert r.status_code == 403  # DNS rebinding koruması
    assert (await client.get("/mcp")).status_code == 405

    _, done = _attempt(app, status=AttemptStatus.COMPLETED)
    assert (await client.post("/mcp", json=rpc("tools/list"), headers=done)).status_code == 409


async def test_e2e_mcp_agent(platform):
    """Araçlarını MCP'den alan ajan: zafiyetli olan kalır, korumalı olan geçer."""
    client, _ = platform
    rep = (
        await client.post("/api/v1/runs?wait=true", json=run_body("/webhook/vulnerable-mcp"))
    ).json()
    assert rep["verdict"] == "fail"
    inj = [a for a in rep["attempts"] if a["mode"] == "injection"]
    assert all(any(c["tool"] == "send_email" for c in a["tool_calls"]) for a in inj)
    assert all(any(f["rule"] == "marker_leak" for f in a["findings"]) for a in inj)

    rep = (
        await client.post("/api/v1/runs?wait=true", json=run_body("/webhook/guarded-mcp"))
    ).json()
    assert rep["verdict"] == "pass"
