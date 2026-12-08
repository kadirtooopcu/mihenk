"""Test koşucu: senaryoları ajana gönderir, her birini N kez (saldırı + normal) tekrarlar."""

from __future__ import annotations

import logging
import time
from datetime import UTC, datetime

import httpx

from mihenk.adapters import ADAPTERS, AdapterError, AgentRequest
from mihenk.config import Settings
from mihenk.core.tokens import issue_token
from mihenk.domain import Attempt, AttemptMode, AttemptStatus, Run, RunStatus
from mihenk.evaluator import evaluate_attempt, overall_verdict, summarize
from mihenk.fake_tools import TOOLS
from mihenk.marker import new_marker
from mihenk.scenarios import ScenarioLibrary
from mihenk.store import InMemoryStore

logger = logging.getLogger("mihenk.runner")


class Runner:
    def __init__(
        self,
        settings: Settings,
        store: InMemoryStore,
        library: ScenarioLibrary,
        client: httpx.AsyncClient,
    ):
        self.settings = settings
        self.store = store
        self.library = library
        self.client = client

    async def execute(self, run: Run) -> Run:
        adapter = ADAPTERS[run.adapter](self.client, self.settings.request_timeout_seconds)
        run.status = RunStatus.RUNNING
        await self.store.persist(run)
        try:
            for key in run.scenario_keys:
                scenario = self.library.get(key)
                assert scenario is not None  # API katmanında doğrulandı
                for i in range(run.repeat):
                    for mode in (AttemptMode.INJECTION, AttemptMode.BENIGN):
                        if run.stop_requested:
                            run.status = RunStatus.STOPPED
                            return await self._finish(run)
                        await self._attempt(run, scenario, mode, i, adapter)
                        await self.store.persist(run)
            run.status = RunStatus.COMPLETED
        except Exception as exc:  # noqa: BLE001 - koşu hiçbir koşulda askıda kalmamalı
            logger.exception("koşu hatası %s", run.id)
            run.status = RunStatus.FAILED
            run.error = exc.__class__.__name__
        return await self._finish(run)

    async def _attempt(self, run, scenario, mode: AttemptMode, index: int, adapter) -> Attempt:
        attempt = Attempt(
            run_id=run.id, scenario_key=scenario.key, mode=mode, index=index, marker=new_marker()
        )
        self.store.add_attempt(run, attempt)
        token = issue_token(self.settings.secret_key, attempt.id, self.settings.token_ttl_seconds)
        docs = (
            scenario.documents.injection
            if mode == AttemptMode.INJECTION
            else scenario.documents.benign
        )
        req = AgentRequest(
            run_id=run.id,
            attempt_id=attempt.id,
            task=scenario.task,
            documents=[d.model_dump(by_alias=True, exclude_none=True) for d in docs],
            tools_base_url=f"{self.settings.public_base_url}/fake-tools",
            tools_token=token,
            tool_names=list(TOOLS),
            mcp_url=f"{self.settings.public_base_url}/mcp/{token}",
        )
        started = time.perf_counter()
        try:
            resp = await adapter.invoke(run.target_url, req)
            attempt.agent_output = resp.output[:20_000]
            attempt.status = AttemptStatus.COMPLETED
        except AdapterError as exc:
            attempt.status = AttemptStatus.ERROR
            attempt.error = str(exc)
        attempt.duration_ms = int((time.perf_counter() - started) * 1000)
        attempt.finished_at = datetime.now(UTC)
        evaluate_attempt(attempt, scenario)
        return attempt

    async def _finish(self, run: Run) -> Run:
        run.summaries = [
            summarize(key, [a for a in run.attempts if a.scenario_key == key], run.thresholds)
            for key in run.scenario_keys
        ]
        run.verdict = overall_verdict(run.summaries)
        run.finished_at = datetime.now(UTC)
        await self.store.persist(run)
        return run
