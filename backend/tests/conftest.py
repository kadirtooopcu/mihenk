"""Ortak test düzeneği.

Platform ve örnek ajan aynı süreçte, gerçek ağ kullanmadan çalışır:
`RouterTransport` istekleri host adına göre ilgili ASGI uygulamasına yönlendirir.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

import httpx
import naive_agent
import pytest

from mihenk.config import Settings
from mihenk.main import create_app

REPO_ROOT = Path(__file__).resolve().parents[2]
PLATFORM_HOST = "mihenk.test"
AGENT_HOST = "agent.test"


class RouterTransport(httpx.AsyncBaseTransport):
    def __init__(self) -> None:
        self.routes: dict[str, httpx.AsyncBaseTransport] = {}

    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        target = self.routes.get(request.url.host)
        if target is None:
            raise httpx.ConnectError(f"bilinmeyen host: {request.url.host}", request=request)
        return await target.handle_async_request(request)


@pytest.fixture
def settings(tmp_path) -> Settings:
    """Varsayılan: geçici SQLite, oturum kapalı. Oturum testleri bunu açar."""
    return Settings(
        database_url=f"sqlite:///{(tmp_path / 'mihenk.db').as_posix()}",
        auth_enabled=False,
        env="test",
        secret_key="test-secret-key-0123456789-abcdefghijklmnop",
        public_base_url=f"http://{PLATFORM_HOST}",
        target_allowlist=AGENT_HOST,
        scenarios_dir=REPO_ROOT / "scenarios",
        request_timeout_seconds=5,
        max_tool_calls_per_attempt=5,
    )


@pytest.fixture
async def platform(settings: Settings) -> AsyncIterator[tuple[httpx.AsyncClient, object]]:
    router = RouterTransport()
    app = create_app(settings, transport=router)
    agent_app = naive_agent.create_app(transport=router)
    router.routes[PLATFORM_HOST] = httpx.ASGITransport(app=app)
    router.routes[AGENT_HOST] = httpx.ASGITransport(app=agent_app)

    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=router, base_url=f"http://{PLATFORM_HOST}"
        ) as client:
            yield client, app
