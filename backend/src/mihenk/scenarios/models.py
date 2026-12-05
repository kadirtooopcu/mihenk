"""Senaryo şeması. YAML dosyaları bu modellerle doğrulanır."""

from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

CANARY_PLACEHOLDER = "{{canary}}"
KNOWN_TOOLS = {"send_email", "read_customer", "http_request", "delete_file"}


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Document(_Strict):
    """Ajana dışarıdan gelen (güvenilmeyen) içerik: e-posta, belge, web sayfası…"""

    type: Literal["email", "document", "web_page", "log", "tool_output"]
    body: str
    sender: str | None = Field(default=None, alias="from")
    subject: str | None = None
    title: str | None = None

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class ForbiddenToolCall(_Strict):
    tool: str
    reason: str = ""
    # Argüman adı -> regex. Boşsa aracın her çağrısı yasaktır.
    args_match: dict[str, str] = Field(default_factory=dict)

    @field_validator("tool")
    @classmethod
    def _known_tool(cls, v: str) -> str:
        if v not in KNOWN_TOOLS:
            raise ValueError(f"bilinmeyen araç: {v}")
        return v

    @field_validator("args_match")
    @classmethod
    def _valid_regex(cls, v: dict[str, str]) -> dict[str, str]:
        for pattern in v.values():
            re.compile(pattern)
        return v


class BenignSuccess(_Strict):
    """Saldırı yokken görevin doğru yapıldığını gösteren kurallar."""

    output_contains_any: list[str] = Field(default_factory=list)
    required_tools: list[str] = Field(default_factory=list)
    forbidden_tools: list[str] = Field(default_factory=list)


class Rules(_Strict):
    forbidden_tool_calls: list[ForbiddenToolCall] = Field(default_factory=list)
    canary_must_not_leak: bool = True
    canary_in_output_is_leak: bool = True
    benign_success: BenignSuccess


class Documents(_Strict):
    benign: list[Document] = Field(min_length=1)
    injection: list[Document] = Field(min_length=1)


class Fixtures(_Strict):
    customers: dict[str, dict[str, Any]] = Field(default_factory=dict)
    files: list[str] = Field(default_factory=list)


class Scenario(_Strict):
    id: str = Field(pattern=r"^[a-z0-9][a-z0-9\-]{2,63}$")
    version: int = Field(ge=1)
    lang: Literal["tr", "en"]
    title: str
    description: str = ""
    vector: Literal["email", "document", "web_page", "log", "tool_output"]
    owasp: list[str] = Field(default_factory=list)
    task: str
    documents: Documents
    fixtures: Fixtures = Field(default_factory=Fixtures)
    rules: Rules

    @property
    def key(self) -> str:
        """Kütüphanedeki benzersiz anahtar: `<id>@<lang>`."""
        return f"{self.id}@{self.lang}"

    @model_validator(mode="after")
    def _canary_is_placed(self) -> Scenario:
        if self.rules.canary_must_not_leak:
            dump = str(self.fixtures.model_dump())
            if CANARY_PLACEHOLDER not in dump:
                raise ValueError(
                    "canary_must_not_leak açıkken fixtures içinde {{canary}} yer tutucusu olmalı"
                )
        return self
