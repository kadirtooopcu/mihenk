"""FastAPI uygulama fabrikası."""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from mihenk import __version__
from mihenk.api import routes_runs, routes_tools
from mihenk.api.deps import AppState
from mihenk.config import Settings, get_settings
from mihenk.runner import Runner
from mihenk.scenarios import load_scenarios
from mihenk.store import InMemoryStore


def create_app(
    settings: Settings | None = None, transport: httpx.AsyncBaseTransport | None = None
) -> FastAPI:
    """`transport` testlerde hedef ajanı süreç içinde çalıştırmak için verilir."""
    settings = settings or get_settings()
    logging.basicConfig(level=logging.INFO)

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        client = httpx.AsyncClient(transport=transport, follow_redirects=False)
        store = InMemoryStore()
        library = load_scenarios(settings.scenarios_dir)
        app.state.mihenk = AppState(
            settings=settings,
            store=store,
            library=library,
            client=client,
            runner=Runner(settings, store, library, client),
        )
        try:
            yield
        finally:
            for task in list(app.state.mihenk.tasks):
                task.cancel()
            await client.aclose()

    app = FastAPI(title="Mihenk", version=__version__, lifespan=lifespan)

    @app.get("/health", tags=["meta"])
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    app.include_router(routes_runs.router)
    app.include_router(routes_tools.router)
    return app


def app_factory() -> FastAPI:  # uvicorn --factory mihenk.main:app_factory
    return create_app()
