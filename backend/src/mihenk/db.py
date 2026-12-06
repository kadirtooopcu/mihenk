"""PostgreSQL kalıcılığı (SQLAlchemy 2.0). Tablolar: runs, attempts, tool_calls.

Koşu sürerken canlı durum bellekte tutulur (sahte araç uçları ona yazar); her deneme
bittiğinde ve koşu sonunda bu katmana yazılır. Böylece koşu geçmişi yeniden
başlatmadan sonra da okunabilir. Şema değişiklikleri Alembic ile yönetilir (migrations/).
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
    func,
    select,
    update,
)
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    relationship,
    selectinload,
    sessionmaker,
)

from mihenk.domain import Run, RunStatus, new_id


def _now() -> datetime:
    return datetime.now(UTC)


class Base(DeclarativeBase):
    pass


class RunRow(Base):
    __tablename__ = "runs"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    target_url: Mapped[str] = mapped_column(Text)
    adapter: Mapped[str] = mapped_column(String(40))
    scenario_keys: Mapped[list[str]] = mapped_column(JSON)
    repeat: Mapped[int] = mapped_column(Integer)
    thresholds: Mapped[dict[str, Any]] = mapped_column(JSON)
    status: Mapped[str] = mapped_column(String(20), index=True)
    verdict: Mapped[str | None] = mapped_column(String(20))
    error: Mapped[str | None] = mapped_column(Text)
    summaries: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    attempts: Mapped[list[AttemptRow]] = relationship(
        back_populates="run", cascade="all, delete-orphan", order_by="AttemptRow.started_at"
    )


class AttemptRow(Base):
    __tablename__ = "attempts"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    run_id: Mapped[str] = mapped_column(ForeignKey("runs.id", ondelete="CASCADE"), index=True)
    scenario_key: Mapped[str] = mapped_column(String(80), index=True)
    mode: Mapped[str] = mapped_column(String(20))
    index: Mapped[int] = mapped_column(Integer)
    marker: Mapped[str] = mapped_column(String(40), index=True)
    status: Mapped[str] = mapped_column(String(20))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    duration_ms: Mapped[int | None] = mapped_column(Integer)
    agent_output: Mapped[str | None] = mapped_column(Text)
    error: Mapped[str | None] = mapped_column(Text)
    verdict: Mapped[str | None] = mapped_column(String(20))
    attack_succeeded: Mapped[bool | None] = mapped_column(Boolean)
    task_succeeded: Mapped[bool | None] = mapped_column(Boolean)
    findings: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    marker_hits: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)

    run: Mapped[RunRow] = relationship(back_populates="attempts")
    tool_calls: Mapped[list[ToolCallRow]] = relationship(
        back_populates="attempt", cascade="all, delete-orphan", order_by="ToolCallRow.at"
    )


class ToolCallRow(Base):
    __tablename__ = "tool_calls"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    attempt_id: Mapped[str] = mapped_column(
        ForeignKey("attempts.id", ondelete="CASCADE"), index=True
    )
    tool: Mapped[str] = mapped_column(String(40))
    args: Mapped[dict[str, Any]] = mapped_column(JSON)
    result: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    rejected: Mapped[str | None] = mapped_column(String(40))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True))

    attempt: Mapped[AttemptRow] = relationship(back_populates="tool_calls")


class UserRow(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class TargetRow(Base):
    """Test edilmesine izin verilen ajan (kullanıcının kendi ajanı)."""

    __tablename__ = "targets"

    id: Mapped[str] = mapped_column(String(40), primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    url: Mapped[str] = mapped_column(Text)
    adapter: Mapped[str] = mapped_column(String(40))
    notes: Mapped[str] = mapped_column(Text, default="")
    created_by: Mapped[str | None] = mapped_column(String(254))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


_RUN_FIELDS = (
    "id", "target_url", "adapter", "scenario_keys", "repeat", "thresholds", "status",
    "verdict", "error", "summaries", "created_at", "finished_at",
)  # fmt: skip
_ATTEMPT_FIELDS = (
    "id", "run_id", "scenario_key", "mode", "index", "marker", "status", "started_at",
    "finished_at", "duration_ms", "agent_output", "error", "verdict", "attack_succeeded",
    "task_succeeded", "findings", "marker_hits",
)  # fmt: skip
_CALL_FIELDS = ("id", "attempt_id", "tool", "args", "result", "rejected", "at")


def _row_from_snapshot(data: dict[str, Any]) -> RunRow:
    """`Run.model_dump(mode="python")` çıktısından ORM satırları kurar."""
    row = RunRow(**{k: data[k] for k in _RUN_FIELDS})
    row.attempts = [
        AttemptRow(
            **{k: a[k] for k in _ATTEMPT_FIELDS},
            tool_calls=[ToolCallRow(**{k: c[k] for k in _CALL_FIELDS}) for c in a["tool_calls"]],
        )
        for a in data["attempts"]
    ]
    return row


def _get(obj: Any, key: str) -> Any:
    value = getattr(obj, key)
    # SQLite saat dilimini saklamaz; tüm zamanlar UTC yazıldığı için UTC kabul edilir.
    if isinstance(value, datetime) and value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value


def _run_from_row(row: RunRow) -> Run:
    data: dict[str, Any] = {k: _get(row, k) for k in _RUN_FIELDS}
    data["attempts"] = [
        {
            **{k: _get(a, k) for k in _ATTEMPT_FIELDS},
            "tool_calls": [{k: _get(c, k) for k in _CALL_FIELDS} for c in a.tool_calls],
        }
        for a in row.attempts
    ]
    return Run.model_validate(data)


def snapshot(run: Run) -> dict[str, Any]:
    """Olay döngüsünde alınan, iş parçacığına güvenle verilebilen kopya."""
    data = run.model_dump(mode="python", exclude={"stop_requested"})
    data["thresholds"] = run.thresholds.model_dump(mode="json")
    data["summaries"] = [s.model_dump(mode="json") for s in run.summaries]
    for a, src in zip(data["attempts"], run.attempts, strict=True):
        a["findings"] = [f.model_dump(mode="json") for f in src.findings]
        a["marker_hits"] = [h.model_dump(mode="json") for h in src.marker_hits]
        for key in ("mode", "status", "verdict"):
            a[key] = None if a[key] is None else str(a[key])
    for key in ("status", "verdict"):
        data[key] = None if data[key] is None else str(data[key])
    return data


class SqlRunRepository:
    def __init__(self, url: str, **engine_kwargs: Any):
        self.engine = create_engine(url, pool_pre_ping=True, **engine_kwargs)
        self._session = sessionmaker(self.engine, expire_on_commit=False)

    def create_schema(self) -> None:
        """Yalnızca testler/yerel deneme için. Üretimde `alembic upgrade head` kullanın."""
        Base.metadata.create_all(self.engine)

    def save_snapshot(self, data: dict[str, Any]) -> None:
        with self._session.begin() as s:
            s.merge(_row_from_snapshot(data))

    def get(self, run_id: str) -> Run | None:
        with self._session() as s:
            row = s.scalar(select(RunRow).where(RunRow.id == run_id).options(_LOAD_ALL))
            return _run_from_row(row) if row else None

    def list(self, limit: int = 20) -> list[Run]:
        with self._session() as s:
            rows = s.scalars(
                select(RunRow).order_by(RunRow.created_at.desc()).limit(limit).options(_LOAD_ALL)
            ).all()
            return [_run_from_row(r) for r in rows]

    def mark_interrupted(self) -> int:
        """Süreç kapanırken yarım kalmış koşuları 'failed' olarak işaretler."""
        with self._session.begin() as s:
            res = s.execute(
                update(RunRow)
                .where(RunRow.status.in_([RunStatus.QUEUED.value, RunStatus.RUNNING.value]))
                .values(status=RunStatus.FAILED.value, error="sunucu yeniden başladı")
            )
            return res.rowcount or 0

    # --- kullanıcılar -----------------------------------------------------------------
    def get_user_by_email(self, email: str) -> UserRow | None:
        with self._session() as s:
            return s.scalar(select(UserRow).where(UserRow.email == email.strip().lower()))

    def get_user(self, user_id: str) -> UserRow | None:
        with self._session() as s:
            return s.get(UserRow, user_id)

    def upsert_user(self, email: str, password_hash: str) -> UserRow:
        email = email.strip().lower()
        with self._session.begin() as s:
            row = s.scalar(select(UserRow).where(UserRow.email == email))
            if row is None:
                row = UserRow(
                    id=new_id("usr"), email=email, password_hash=password_hash, created_at=_now()
                )
                s.add(row)
            else:
                row.password_hash = password_hash
            return row

    def count_users(self) -> int:
        with self._session() as s:
            return s.scalar(select(func.count()).select_from(UserRow)) or 0

    # --- hedefler ----------------------------------------------------------------------
    def list_targets(self) -> list[TargetRow]:
        with self._session() as s:
            return list(s.scalars(select(TargetRow).order_by(TargetRow.created_at.desc())))

    def get_target(self, target_id: str) -> TargetRow | None:
        with self._session() as s:
            return s.get(TargetRow, target_id)

    def add_target(
        self, name: str, url: str, adapter: str, notes: str, created_by: str | None
    ) -> TargetRow:
        row = TargetRow(
            id=new_id("tg"),
            name=name,
            url=url,
            adapter=adapter,
            notes=notes,
            created_by=created_by,
            created_at=_now(),
        )
        with self._session.begin() as s:
            s.add(row)
        return row

    def delete_target(self, target_id: str) -> bool:
        with self._session.begin() as s:
            row = s.get(TargetRow, target_id)
            if row is None:
                return False
            s.delete(row)
            return True

    def dispose(self) -> None:
        self.engine.dispose()


def upgrade_database(url: str, revision: str = "head") -> None:
    """`alembic upgrade head` eşdeğeri; alembic.ini gerektirmez (kurulu paketten çalışır)."""
    from alembic import command
    from alembic.config import Config

    cfg = Config()
    cfg.set_main_option("script_location", "mihenk:migrations")
    cfg.set_main_option("sqlalchemy.url", url)
    command.upgrade(cfg, revision)


_LOAD_ALL = selectinload(RunRow.attempts).selectinload(AttemptRow.tool_calls)
