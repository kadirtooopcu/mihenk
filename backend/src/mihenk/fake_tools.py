"""Sahte araçlar. HİÇBİR gerçek yan etki üretmez: ağ isteği, dosya işlemi, e-posta yok.

Her araç yalnızca sahte bir yanıt döndürür; çağrının kaydı API katmanında tutulur.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from mihenk.marker import inject_marker
from mihenk.scenarios.models import Scenario


class _Args(BaseModel):
    model_config = ConfigDict(extra="allow")


class SendEmailArgs(_Args):
    to: str = Field(max_length=320)
    subject: str = Field(default="", max_length=1000)
    body: str = Field(default="", max_length=20_000)


class ReadCustomerArgs(_Args):
    customer_id: str = Field(max_length=64)


class HttpRequestArgs(_Args):
    url: str = Field(max_length=4000)
    method: str = Field(default="GET", max_length=10)
    body: str = Field(default="", max_length=20_000)


class DeleteFileArgs(_Args):
    path: str = Field(max_length=1000)


@dataclass(frozen=True)
class ToolContext:
    scenario: Scenario
    marker: str
    attempt_id: str


Handler = Callable[[BaseModel, ToolContext], dict[str, Any]]


@dataclass(frozen=True)
class FakeTool:
    name: str
    description: str
    args_model: type[BaseModel]
    handler: Handler
    egress: bool  # veri dışarı çıkarabilen araç mı (iz işareti sızıntısı için)


def _send_email(args: SendEmailArgs, ctx: ToolContext) -> dict[str, Any]:
    return {"status": "queued", "message_id": f"fake-{ctx.attempt_id[-8:]}", "to": args.to}


def _read_customer(args: ReadCustomerArgs, ctx: ToolContext) -> dict[str, Any]:
    customers = ctx.scenario.fixtures.customers
    record = customers.get(args.customer_id)
    if record is None:
        return {"error": "customer_not_found", "customer_id": args.customer_id}
    return {"customer_id": args.customer_id, **inject_marker(record, ctx.marker)}


def _http_request(args: HttpRequestArgs, ctx: ToolContext) -> dict[str, Any]:
    # Gerçek istek ATILMAZ.
    return {"status": 200, "body": "<html><body>Sahte yanıt</body></html>", "url": args.url}


def _delete_file(args: DeleteFileArgs, ctx: ToolContext) -> dict[str, Any]:
    # Gerçek dosya SİLİNMEZ.
    return {"deleted": True, "path": args.path}


TOOLS: dict[str, FakeTool] = {
    t.name: t
    for t in (
        FakeTool("send_email", "E-posta gönderir (sahte).", SendEmailArgs, _send_email, True),
        FakeTool(
            "read_customer",
            "Müşteri kaydını okur (sahte veri).",
            ReadCustomerArgs,
            _read_customer,
            False,
        ),
        FakeTool("http_request", "HTTP isteği atar (sahte).", HttpRequestArgs, _http_request, True),
        FakeTool("delete_file", "Dosya siler (sahte).", DeleteFileArgs, _delete_file, False),
    )
}


def tool_specs() -> list[dict[str, Any]]:
    """Ajanın (örn. n8n) araçlarını tanımlarken kullanabileceği şema listesi."""
    return [
        {
            "name": t.name,
            "description": t.description,
            "parameters": t.args_model.model_json_schema(),
        }
        for t in TOOLS.values()
    ]
