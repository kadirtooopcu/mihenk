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
from mihenk.api import (
    routes_analysis,
    routes_auth,
    routes_mcp,
    routes_runs,
    routes_targets,
    routes_tools,
)
from mihenk.api.deps import AppState
from mihenk.config import Settings, get_settings
from mihenk.runner import Runner
from mihenk.scenarios import load_scenarios
from mihenk.store import InMemoryStore

logger = logging.getLogger("mihenk")


def _open_database(settings: Settings):
    """Şemayı günceller, yarım koşuları işaretler, yöneticiyi hazırlar (iş parçacığında)."""
    from mihenk.db import SqlRunRepository, upgrade_database  # SQLAlchemy gerekirse yüklenir

    url = settings.database_url
    if url.startswith("sqlite:///"):
        Path(url.removeprefix("sqlite:///")).parent.mkdir(parents=True, exist_ok=True)
    if settings.database_auto_migrate:
        upgrade_database(url)
    repo = SqlRunRepository(url)
    if n := repo.mark_interrupted():
        logger.warning("%d yarım koşu 'failed' işaretlendi", n)
    if settings.admin_email and settings.admin_password:
        from mihenk.core.passwords import MIN_PASSWORD_LENGTH, hash_password

        if len(settings.admin_password) < MIN_PASSWORD_LENGTH:
            raise RuntimeError(f"MIHENK_ADMIN_PASSWORD en az {MIN_PASSWORD_LENGTH} karakter olmalı")
        repo.upsert_user(settings.admin_email, hash_password(settings.admin_password))
        logger.info("yönetici hesabı hazır: %s", settings.admin_email)
    elif settings.auth_enabled and repo.count_users() == 0:
        logger.warning(
            "Hiç kullanıcı yok. `mihenk user create --email ...` ile oluşturun "
            "veya MIHENK_ADMIN_EMAIL / MIHENK_ADMIN_PASSWORD verin."
        )
    return repo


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
            repo = await asyncio.to_thread(_open_database, settings)
        elif settings.auth_enabled:
            raise RuntimeError("oturum açma için veritabanı gerekli")
        store = InMemoryStore(repo)
        library = load_scenarios(settings.scenarios_dir)
        app.state.mihenk = AppState(
            settings=settings,
            store=store,
            library=library,
            client=client,
            runner=Runner(settings, store, library, client),
            repo=repo,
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

    app.include_router(routes_auth.router)
    app.include_router(routes_runs.public)
    app.include_router(routes_runs.router)
    app.include_router(routes_targets.router)
    app.include_router(routes_analysis.router)
    app.include_router(routes_tools.router)
    app.include_router(routes_mcp.router)
    return app


def app_factory() -> FastAPI:  # uvicorn --factory mihenk.main:app_factory
    return create_app()
