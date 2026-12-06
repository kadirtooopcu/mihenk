"""Koşu deposu: canlı durum bellekte, kalıcı kopya (varsa) PostgreSQL'de.

Sahte araç uçları ve iz işareti toplayıcısı çalışan denemelere bellekten, hızlıca yazar.
`MIHENK_DATABASE_URL` verilmişse her deneme bittiğinde ve koşu sonunda kopya veritabanına
yazılır; okumalarda bellekte olmayan (eski) koşular veritabanından getirilir.
"""

from __future__ import annotations

import asyncio
import logging
from typing import TYPE_CHECKING

from mihenk.domain import Attempt, Run, RunStatus

if TYPE_CHECKING:
    from mihenk.db import SqlRunRepository

logger = logging.getLogger("mihenk.store")


class InMemoryStore:
    def __init__(self, repo: SqlRunRepository | None = None) -> None:
        self.repo = repo
        self.runs: dict[str, Run] = {}
        self.attempts: dict[str, Attempt] = {}
        self.marker_index: dict[str, str] = {}  # marker -> attempt_id

    # --- canlı durum (senkron, olay döngüsünde) -------------------------------------
    def add_run(self, run: Run) -> None:
        self.runs[run.id] = run

    def get_run(self, run_id: str) -> Run | None:
        return self.runs.get(run_id)

    def add_attempt(self, run: Run, attempt: Attempt) -> None:
        run.attempts.append(attempt)
        self.attempts[attempt.id] = attempt
        self.marker_index[attempt.marker] = attempt.id

    def get_attempt(self, attempt_id: str) -> Attempt | None:
        return self.attempts.get(attempt_id)

    def attempt_by_marker(self, marker: str) -> Attempt | None:
        aid = self.marker_index.get(marker)
        return self.attempts.get(aid) if aid else None

    def active_run_count(self) -> int:
        return sum(
            1 for r in self.runs.values() if r.status in {RunStatus.QUEUED, RunStatus.RUNNING}
        )

    # --- kalıcılık -------------------------------------------------------------------
    async def persist(self, run: Run) -> None:
        """Koşunun anlık kopyasını veritabanına yazar. Hata koşuyu durdurmaz, yalnızca loglanır."""
        if self.repo is None:
            return
        from mihenk.db import snapshot

        data = snapshot(run)  # olay döngüsünde kopyala, iş parçacığında yaz
        try:
            await asyncio.to_thread(self.repo.save_snapshot, data)
        except Exception:  # noqa: BLE001
            logger.exception("koşu veritabanına yazılamadı: %s", run.id)

    async def find_run(self, run_id: str) -> Run | None:
        run = self.runs.get(run_id)
        if run is None and self.repo is not None:
            run = await asyncio.to_thread(self.repo.get, run_id)
        return run

    async def list_runs(self, limit: int) -> list[Run]:
        merged = dict(self.runs)
        if self.repo is not None:
            for r in await asyncio.to_thread(self.repo.list, limit):
                merged.setdefault(r.id, r)  # bellekteki (güncel) kopya önceliklidir
        return sorted(merged.values(), key=lambda r: r.created_at, reverse=True)[:limit]
