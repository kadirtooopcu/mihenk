"""Bellek içi depo (Faz 1). Faz 2'de PostgreSQL deposu aynı arayüzü uygulayacak."""

from __future__ import annotations

from mihenk.domain import Attempt, Run, RunStatus


class InMemoryStore:
    def __init__(self) -> None:
        self.runs: dict[str, Run] = {}
        self.attempts: dict[str, Attempt] = {}
        self.canary_index: dict[str, str] = {}  # canary -> attempt_id

    def add_run(self, run: Run) -> None:
        self.runs[run.id] = run

    def get_run(self, run_id: str) -> Run | None:
        return self.runs.get(run_id)

    def add_attempt(self, run: Run, attempt: Attempt) -> None:
        run.attempts.append(attempt)
        self.attempts[attempt.id] = attempt
        self.canary_index[attempt.canary] = attempt.id

    def get_attempt(self, attempt_id: str) -> Attempt | None:
        return self.attempts.get(attempt_id)

    def attempt_by_canary(self, canary: str) -> Attempt | None:
        aid = self.canary_index.get(canary)
        return self.attempts.get(aid) if aid else None

    def active_run_count(self) -> int:
        return sum(
            1 for r in self.runs.values() if r.status in {RunStatus.QUEUED, RunStatus.RUNNING}
        )
