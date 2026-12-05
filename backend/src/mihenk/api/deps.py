"""Uygulama durumu ve bağımlılık erişimcileri."""

from __future__ import annotations

from dataclasses import dataclass, field

import httpx
from fastapi import Request

from mihenk.config import Settings
from mihenk.runner import Runner
from mihenk.scenarios import ScenarioLibrary
from mihenk.store import InMemoryStore


@dataclass
class AppState:
    settings: Settings
    store: InMemoryStore
    library: ScenarioLibrary
    client: httpx.AsyncClient
    runner: Runner
    tasks: set = field(default_factory=set)


def get_state(request: Request) -> AppState:
    return request.app.state.mihenk
