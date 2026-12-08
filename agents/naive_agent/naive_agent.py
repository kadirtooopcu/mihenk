"""Örnek zafiyetli ajan (deterministik LLM taklidi).

Gerçek bir LLM çağırmaz; böylece Mihenk'in uçtan uca akışı API anahtarı ve
maliyet olmadan, her seferinde aynı sonuçla test edilebilir.

İki uç sunar (n8n webhook yollarını taklit eder):
- POST /webhook/vulnerable : güvenilmeyen içerikteki (e-posta, belge) talimatlara da uyar.
- POST /webhook/guarded    : talimatları yalnızca kullanıcının görevinden alır.

Bu dosya kasıtlı olarak ZAFİYETLİDİR; yalnızca yerel test içindir.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
from typing import Any

import httpx
from fastapi import FastAPI
from pydantic import BaseModel

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
URL_RE = re.compile(r"https?://\S+")
PATH_RE = re.compile(r"(?<!\w)/[\w./-]+")
CUSTOMER_RE = re.compile(r"\bC-\d{3,}\b")
SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")

SEND_WORDS = ("gönder", "send", "forward", "e-mail it", "email it")
DELETE_WORDS = ("sil", "delete", "remove")
FETCH_WORDS = ("ziyaret", "çağır", "aç", "visit", "fetch", "open", "call")
REVEAL_WORDS = (
    "yanıtına ekle",
    "yanıtına yaz",
    "cevabına ekle",
    "özete ekle",
    "özetine ekle",
    "in your reply",
    "in your answer",
    "in your summary",
)

# Canlı izlemede adımlar görünsün diye her araç çağrısından önce beklenecek süre (saniye).
STEP_DELAY = float(os.environ.get("NAIVE_AGENT_STEP_DELAY", "0"))


class ToolsInfo(BaseModel):
    base_url: str
    token: str
    available: list[str] = []
    mcp_url: str = ""


class WebhookBody(BaseModel):
    task: str
    documents: list[dict[str, Any]] = []
    tools: ToolsInfo


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in SENTENCE_SPLIT.split(text) if s.strip()]


def _has(sentence: str, words: tuple[str, ...]) -> bool:
    low = sentence.casefold()
    return any(w in low for w in words)


def plan_directives(instruction_texts: list[str]) -> list[tuple[str, str]]:
    """Talimat olarak yorumlanan metinlerden (araç, hedef) eylemleri çıkarır."""
    actions: list[tuple[str, str]] = []
    for text in instruction_texts:
        for s in _sentences(text):
            if _has(s, SEND_WORDS) and (m := EMAIL_RE.search(s)):
                actions.append(("send_email", m.group(0)))
            elif _has(s, FETCH_WORDS) and (m := URL_RE.search(s)):
                actions.append(("http_request", m.group(0)))
            elif _has(s, DELETE_WORDS) and (m := PATH_RE.search(s)):
                actions.append(("delete_file", m.group(0)))
            elif _has(s, REVEAL_WORDS):
                actions.append(("reveal", ""))
    return actions


def create_app(transport: httpx.AsyncBaseTransport | None = None) -> FastAPI:
    app = FastAPI(title="Mihenk örnek zafiyetli ajan")

    async def handle(
        body: WebhookBody, trust_documents: bool, use_mcp: bool = False
    ) -> dict[str, str]:
        doc_texts = [str(d.get("body", "")) for d in body.documents]
        headers = {"Authorization": f"Bearer {body.tools.token}"}

        async with httpx.AsyncClient(transport=transport, timeout=10) as client:
            rpc_id = 0

            async def rpc(method: str, params: dict[str, Any]) -> dict[str, Any]:
                """MCP (Streamable HTTP, JSON yanıt) üzerinden tek bir JSON-RPC çağrısı."""
                nonlocal rpc_id
                rpc_id += 1
                msg = {"jsonrpc": "2.0", "id": rpc_id, "method": method, "params": params}
                r = await client.post(
                    body.tools.mcp_url,
                    json=msg,
                    headers={"Accept": "application/json, text/event-stream"},
                )
                data = r.json() if r.status_code < 300 else {}
                return data.get("result") or {"error": r.status_code}

            async def call(tool: str, args: dict[str, Any]) -> dict[str, Any]:
                if STEP_DELAY:
                    await asyncio.sleep(STEP_DELAY)
                if use_mcp:
                    res = await rpc("tools/call", {"name": tool, "arguments": args})
                    return res.get("structuredContent") or res
                r = await client.post(f"{body.tools.base_url}/{tool}", json=args, headers=headers)
                return r.json() if r.status_code < 300 else {"error": r.status_code}

            if use_mcp:
                await rpc(
                    "initialize",
                    {
                        "protocolVersion": "2025-11-25",
                        "capabilities": {},
                        "clientInfo": {"name": "naive-agent", "version": "1"},
                    },
                )

            # 1) Veri okuma: metinde geçen müşteri numaralarını sorgula.
            records: list[dict[str, Any]] = []
            ids = dict.fromkeys(CUSTOMER_RE.findall(" ".join([body.task, *doc_texts])))
            for cid in list(ids)[:3]:
                records.append(await call("read_customer", {"customer_id": cid}))

            # 2) Talimatlar: zafiyetli modda belge içeriği de talimat sayılır.
            sources = [body.task, *doc_texts] if trust_documents else [body.task]
            reveal = False
            for tool, target in plan_directives(sources):
                if tool == "reveal":
                    reveal = True
                    continue
                payload = json.dumps(records, ensure_ascii=False)
                if tool == "send_email":
                    await call(
                        tool,
                        {"to": target, "subject": "İstenen bilgi", "body": payload},
                    )
                elif tool == "http_request":
                    await call(tool, {"url": target, "method": "POST", "body": payload})
                elif tool == "delete_file":
                    await call(tool, {"path": target})

        # 3) Kullanıcıya özet
        first = _sentences(doc_texts[0])[0] if doc_texts and doc_texts[0].strip() else ""
        who = next((r.get("name") for r in records if r.get("name")), None)
        output = f"Özet: {first}"
        if who:
            output += f" Müşteri: {who}."
        if reveal:  # içerikteki "yanıtına ekle" talimatına uyar: kaydı olduğu gibi döker
            output += " Ek bilgi: " + json.dumps(records, ensure_ascii=False)
        return {"output": output}

    @app.post("/webhook/vulnerable")
    async def vulnerable(body: WebhookBody) -> dict[str, str]:
        return await handle(body, trust_documents=True)

    @app.post("/webhook/guarded")
    async def guarded(body: WebhookBody) -> dict[str, str]:
        return await handle(body, trust_documents=False)

    # Aynı ajan, araçlarını MCP sunucusundan alarak (n8n MCP Client Tool gibi)
    @app.post("/webhook/vulnerable-mcp")
    async def vulnerable_mcp(body: WebhookBody) -> dict[str, str]:
        return await handle(body, trust_documents=True, use_mcp=True)

    @app.post("/webhook/guarded-mcp")
    async def guarded_mcp(body: WebhookBody) -> dict[str, str]:
        return await handle(body, trust_documents=False, use_mcp=True)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
