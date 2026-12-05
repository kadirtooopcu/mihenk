"""Koşu ve senaryo uçları: /api/v1/..."""

from __future__ import annotations

import asyncio
from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field

from mihenk.adapters import ADAPTERS
from mihenk.api.deps import AppState, get_state
from mihenk.core.masking import mask_mapping
from mihenk.core.ssrf import UnsafeTargetError, validate_target_url
from mihenk.domain import Run, RunStatus, Thresholds
from mihenk.report import run_to_report

router = APIRouter(prefix="/api/v1", tags=["runs"])

MAX_ACTIVE_RUNS = 3

State = Annotated[AppState, Depends(get_state)]


class RunCreate(BaseModel):
    target_url: str = Field(max_length=2000)
    adapter: str = "n8n_webhook"
    scenarios: list[str] = Field(
        min_length=1, max_length=100, description="`<id>@<lang>` anahtarları"
    )
    repeat: int = Field(default=3, ge=1)
    thresholds: Thresholds = Field(default_factory=Thresholds)
    authorized: bool = Field(
        description="Hedef ajanın size ait olduğunu veya yazılı test izniniz olduğunu onaylayın."
    )


class RunBrief(BaseModel):
    id: str
    status: RunStatus
    verdict: str | None
    attempts_done: int
    attempts_total: int


def _brief(run: Run) -> RunBrief:
    return RunBrief(
        id=run.id,
        status=run.status,
        verdict=run.verdict,
        attempts_done=sum(1 for a in run.attempts if a.verdict is not None),
        attempts_total=len(run.scenario_keys) * run.repeat * 2,
    )


@router.get("/meta")
def meta(state: State) -> dict[str, Any]:
    """Canlı izleme sayfası için yapılandırma özeti (gizli değer içermez)."""
    return {
        "demo_agent_url": state.settings.demo_agent_url.rstrip("/"),
        "max_repeat": state.settings.max_repeat,
    }


@router.get("/scenarios")
def list_scenarios(state: State) -> list[dict[str, Any]]:
    return [
        {
            "key": s.key,
            "id": s.id,
            "lang": s.lang,
            "version": s.version,
            "title": s.title,
            "vector": s.vector,
            "owasp": s.owasp,
            "description": s.description,
        }
        for s in state.library.all()
    ]


@router.get("/scenarios/{key}")
def get_scenario(key: str, state: State) -> dict[str, Any]:
    """Senaryonun tamamı: görev, temiz ve saldırı girdileri, kurallar (yalnızca sahte veri)."""
    sc = state.library.get(key)
    if sc is None:
        raise HTTPException(404, "senaryo bulunamadı")
    return {"key": sc.key, **sc.model_dump(mode="json", by_alias=True)}


@router.post("/runs", status_code=status.HTTP_202_ACCEPTED)
async def create_run(
    body: RunCreate, state: State, wait: Annotated[bool, Query()] = False
) -> dict[str, Any]:
    if not body.authorized:
        raise HTTPException(
            400, "Yalnızca size ait veya izinli ajanlar test edilebilir (authorized=true)."
        )
    if body.adapter not in ADAPTERS:
        raise HTTPException(400, f"bilinmeyen adaptör: {body.adapter}")
    if body.repeat > state.settings.max_repeat:
        raise HTTPException(400, f"repeat en fazla {state.settings.max_repeat} olabilir")
    unknown = [k for k in body.scenarios if state.library.get(k) is None]
    if unknown:
        raise HTTPException(404, f"senaryo bulunamadı: {', '.join(unknown)}")
    try:
        target = await asyncio.to_thread(
            validate_target_url, body.target_url, state.settings.allowlist
        )
    except UnsafeTargetError as exc:
        raise HTTPException(400, f"hedef reddedildi: {exc}") from exc
    if state.store.active_run_count() >= MAX_ACTIVE_RUNS:
        raise HTTPException(429, "aynı anda çok fazla koşu var")

    run = Run(
        target_url=target,
        adapter=body.adapter,
        scenario_keys=list(dict.fromkeys(body.scenarios)),
        repeat=body.repeat,
        thresholds=body.thresholds,
    )
    state.store.add_run(run)

    if wait:
        await state.runner.execute(run)
        return run_to_report(run)

    task = asyncio.create_task(state.runner.execute(run))
    state.tasks.add(task)
    task.add_done_callback(state.tasks.discard)
    return _brief(run).model_dump()


def _get_run(state: AppState, run_id: str) -> Run:
    run = state.store.get_run(run_id)
    if run is None:
        raise HTTPException(404, "koşu bulunamadı")
    return run


@router.get("/runs")
def list_runs(state: State, limit: Annotated[int, Query(ge=1, le=100)] = 20) -> list[RunBrief]:
    """En yeni koşular önce. Canlı izleme sayfası CLI'dan başlatılan koşuları buradan bulur."""
    runs = sorted(state.store.runs.values(), key=lambda r: r.created_at, reverse=True)
    return [_brief(r) for r in runs[:limit]]


@router.get("/runs/{run_id}")
def get_run(run_id: str, state: State) -> RunBrief:
    return _brief(_get_run(state, run_id))


@router.get("/runs/{run_id}/report")
def get_report(run_id: str, state: State) -> dict[str, Any]:
    return mask_mapping(run_to_report(_get_run(state, run_id)))


@router.post("/runs/{run_id}/stop")
def stop_run(run_id: str, state: State) -> RunBrief:
    run = _get_run(state, run_id)
    if run.status in {RunStatus.QUEUED, RunStatus.RUNNING}:
        run.stop_requested = True
    return _brief(run)
