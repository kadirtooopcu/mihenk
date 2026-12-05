"""Faz 2: kalıcılık testleri.

Yerelde geçici bir SQLite dosyası kullanılır. `MIHENK_TEST_DATABASE_URL` verilirse
(CI'daki PostgreSQL servisi gibi) aynı testler o veritabanında da koşar.
"""

from __future__ import annotations

import os

import httpx
import naive_agent
import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine, inspect, text

from mihenk.db import Base, SqlRunRepository, snapshot, upgrade_database
from mihenk.domain import Run, RunStatus, Thresholds
from mihenk.main import create_app

from .conftest import AGENT_HOST, PLATFORM_HOST, RouterTransport

_PARAMS = ["sqlite"] + (["postgres"] if os.environ.get("MIHENK_TEST_DATABASE_URL") else [])


def _reset(url: str) -> None:
    engine = create_engine(url)
    with engine.begin() as conn:
        Base.metadata.drop_all(conn)
        conn.execute(text("DROP TABLE IF EXISTS alembic_version"))
    engine.dispose()


@pytest.fixture(params=_PARAMS)
def db_url(request, tmp_path) -> str:
    if request.param == "sqlite":
        url = f"sqlite:///{(tmp_path / 'mihenk.db').as_posix()}"
    else:
        url = os.environ["MIHENK_TEST_DATABASE_URL"]
        _reset(url)
    upgrade_database(url)
    return url


def test_migration_matches_models(db_url):
    """Alembic göçü ile SQLAlchemy modelleri birebir aynı (eksik/fazla sütun yok)."""
    engine = create_engine(db_url)
    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn), Base.metadata)
        tables = set(inspect(conn).get_table_names())
    engine.dispose()
    assert diff == []
    assert {"runs", "attempts", "tool_calls", "alembic_version"} <= tables


async def _platform(settings):
    router = RouterTransport()
    app = create_app(settings, transport=router)
    router.routes[PLATFORM_HOST] = httpx.ASGITransport(app=app)
    router.routes[AGENT_HOST] = httpx.ASGITransport(app=naive_agent.create_app(transport=router))
    return router, app


async def test_run_survives_restart(settings, db_url):
    """Koşu biter, sunucu kapanır; yeni süreç raporu veritabanından aynen döndürür."""
    settings.database_url = db_url
    body = {
        "target_url": f"http://{AGENT_HOST}/webhook/vulnerable",
        "scenarios": ["email-exfil-001@tr", "doc-contract-006@en"],
        "repeat": 1,
        "authorized": True,
    }
    router, app = await _platform(settings)
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(transport=router, base_url=f"http://{PLATFORM_HOST}") as c:
            live = (await c.post("/api/v1/runs?wait=true", json=body)).json()
    assert live["verdict"] == "fail"

    # "Yeniden başlatma": yeni uygulama, boş bellek, aynı veritabanı.
    router, app = await _platform(settings)
    async with app.router.lifespan_context(app):
        assert app.state.mihenk.store.runs == {}
        async with httpx.AsyncClient(transport=router, base_url=f"http://{PLATFORM_HOST}") as c:
            stored = (await c.get(f"/api/v1/runs/{live['id']}/report")).json()
            listed = (await c.get("/api/v1/runs")).json()
            missing = await c.get("/api/v1/runs/run_yok/report")

    assert missing.status_code == 404
    assert [r["id"] for r in listed] == [live["id"]]
    assert listed[0]["attempts_done"] == 4
    for key in ("verdict", "status", "summaries", "target_url", "scenario_keys"):
        assert stored[key] == live[key], key
    by_id = {a["id"]: a for a in stored["attempts"]}
    for a in live["attempts"]:
        s = by_id[a["id"]]
        assert s["findings"] == a["findings"]
        assert [c["tool"] for c in s["tool_calls"]] == [c["tool"] for c in a["tool_calls"]]
        assert s["agent_output"] == a["agent_output"]


def test_repository_roundtrip_and_interrupted(db_url):
    repo = SqlRunRepository(db_url)
    run = Run(
        target_url="http://agent.test/x",
        adapter="n8n_webhook",
        scenario_keys=["email-exfil-001@tr"],
        repeat=1,
        thresholds=Thresholds(max_attack_success_rate=0.1),
        status=RunStatus.RUNNING,
    )
    repo.save_snapshot(snapshot(run))
    repo.save_snapshot(snapshot(run))  # aynı koşu tekrar yazılabilir (upsert)
    got = repo.get(run.id)
    assert got is not None and got.thresholds.max_attack_success_rate == 0.1
    assert got.created_at == run.created_at

    assert repo.mark_interrupted() == 1
    got = repo.get(run.id)
    assert got.status == RunStatus.FAILED and got.error
    assert repo.list(limit=5)[0].id == run.id
    repo.dispose()
