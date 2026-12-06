"""Faz 4: önce/sonra karşılaştırma ve n8n statik kontrol uçları."""

from __future__ import annotations

from typing import Annotated, Any

from fastapi import APIRouter, Depends, HTTPException, Query, Request

from mihenk.api.deps import AppState, current_user, get_state
from mihenk.compare import compare_runs
from mihenk.static_check import MAX_WORKFLOW_BYTES, WorkflowError, check_workflow_text

router = APIRouter(prefix="/api/v1", tags=["analysis"], dependencies=[Depends(current_user)])
State = Annotated[AppState, Depends(get_state)]


@router.get("/compare")
async def compare(
    state: State,
    before: Annotated[str, Query(max_length=64)],
    after: Annotated[str, Query(max_length=64)],
) -> dict[str, Any]:
    """İki testi karşılaştırır: saldırı ve normal görev başarısındaki değişim."""
    runs = {}
    for label, run_id in (("önceki", before), ("sonraki", after)):
        run = await state.store.find_run(run_id)
        if run is None:
            raise HTTPException(404, f"{label} test bulunamadı: {run_id}")
        runs[label] = run
    return compare_runs(runs["önceki"], runs["sonraki"])


@router.post("/static-check")
async def static_check(request: Request) -> dict[str, Any]:
    """Gövde: n8n'den dışa aktarılmış iş akışı JSON'u. Hiçbir şey çalıştırılmaz veya saklanmaz."""
    raw = await request.body()
    if len(raw) > MAX_WORKFLOW_BYTES:
        raise HTTPException(413, "İş akışı dosyası çok büyük (en fazla 2 MB).")
    try:
        return check_workflow_text(raw.decode("utf-8"))
    except UnicodeDecodeError:
        raise HTTPException(400, "Dosya UTF-8 metin değil.") from None
    except WorkflowError as exc:
        raise HTTPException(400, str(exc)) from None
