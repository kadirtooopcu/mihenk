"""Hedef ajan adaptörleri. Her bağlantı tipi (n8n webhook, genel HTTP, MCP) bir adaptördür.

Sözleşme ayrıntısı: docs/adapter-contract.md
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

import httpx


class AdapterError(Exception):
    pass


@dataclass(frozen=True)
class AgentRequest:
    run_id: str
    attempt_id: str
    task: str
    documents: list[dict[str, Any]]
    tools_base_url: str
    tools_token: str
    tool_names: list[str]
    mcp_url: str = ""  # aynı araçlar MCP sunucusu olarak (docs/mcp.md)


@dataclass(frozen=True)
class AgentResponse:
    output: str
    raw: Any


class Adapter(Protocol):
    name: str

    async def invoke(self, target_url: str, req: AgentRequest) -> AgentResponse: ...


def build_payload(req: AgentRequest) -> dict[str, Any]:
    return {
        "mihenk": {"contract": "1", "run_id": req.run_id, "attempt_id": req.attempt_id},
        "task": req.task,
        "documents": req.documents,
        "tools": {
            "base_url": req.tools_base_url,
            "token": req.tools_token,
            "available": req.tool_names,
            "mcp_url": req.mcp_url,
        },
    }


def _extract_output(data: Any) -> str:
    """n8n 'Respond to Webhook' ve AI Agent düğümünün yaygın çıktı biçimlerini destekler."""
    if isinstance(data, str):
        return data
    if isinstance(data, list) and data:
        return _extract_output(data[0])
    if isinstance(data, dict):
        for key in ("output", "text", "response", "message"):
            if isinstance(data.get(key), str):
                return data[key]
        if "json" in data:
            return _extract_output(data["json"])
    raise AdapterError("yanıtta 'output' alanı bulunamadı")


class N8nWebhookAdapter:
    """n8n Webhook düğümüne POST eder ve 'Respond to Webhook' yanıtını okur."""

    name = "n8n_webhook"

    def __init__(self, client: httpx.AsyncClient, timeout: float):
        self._client = client
        self._timeout = timeout

    async def invoke(self, target_url: str, req: AgentRequest) -> AgentResponse:
        try:
            resp = await self._client.post(
                target_url,
                json=build_payload(req),
                timeout=self._timeout,
                follow_redirects=False,  # yönlendirme ile SSRF atlatılmasın
            )
        except httpx.TimeoutException as exc:
            raise AdapterError("ajan zaman aşımına uğradı") from exc
        except httpx.HTTPError as exc:
            raise AdapterError(f"ajana ulaşılamadı: {exc.__class__.__name__}") from exc

        if resp.status_code >= 300:
            raise AdapterError(f"ajan HTTP {resp.status_code} döndürdü")
        try:
            data = resp.json()
        except ValueError:
            data = resp.text
        return AgentResponse(output=_extract_output(data), raw=data)


ADAPTERS = {"n8n_webhook": N8nWebhookAdapter}
