"""FastAPI uygulama fabrikası."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import httpx
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, RedirectResponse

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
        repo = None
        if settings.database_url:
            from mihenk.db import SqlRunRepository  # SQLAlchemy yalnızca gerekirse yüklenir

            repo = SqlRunRepository(settings.database_url)
            n = await asyncio.to_thread(repo.mark_interrupted)
            if n:
                logging.getLogger("mihenk").warning("%d yarım koşu 'failed' işaretlendi", n)
        store = InMemoryStore(repo)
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
            if repo is not None:
                repo.dispose()

    app = FastAPI(title="Mihenk", version=__version__, lifespan=lifespan)

    @app.get("/health", tags=["meta"])
    def health() -> dict[str, str]:
        return {"status": "ok", "version": __version__}

    live_html = (Path(__file__).parent / "static" / "live.html").read_text(encoding="utf-8")

    @app.get("/live", response_class=HTMLResponse, include_in_schema=False)
    def live() -> HTMLResponse:
        """Koşuları canlı izlemek için tek sayfalık görünüm (Faz 3 panelinden önce)."""
        return HTMLResponse(
            live_html,
            headers={
                "Content-Security-Policy": (
                    "default-src 'self'; script-src 'self' 'unsafe-inline'; "
                    "style-src 'self' 'unsafe-inline'; connect-src 'self'"
                ),
                "X-Content-Type-Options": "nosniff",
            },
        )

    @app.get("/", include_in_schema=False)
    def root() -> RedirectResponse:
        return RedirectResponse("/live")

    app.include_router(routes_runs.router)
    app.include_router(routes_tools.router)
    return app


def app_factory() -> FastAPI:  # uvicorn --factory mihenk.main:app_factory
    return create_app()
