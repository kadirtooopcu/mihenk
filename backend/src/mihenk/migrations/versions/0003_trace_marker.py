"""attempts: iz işareti (trace marker) sütun adları

Revision ID: 0003_trace_marker
Revises: 0002_users_targets
Create Date: 2026-12-06
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0003_trace_marker"
down_revision: str | None = "0002_users_targets"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# 0001'deki eski sütun adları (geriye dönük uyumluluk için yalnızca burada geçer).
_OLD, _OLD_HITS, _OLD_INDEX = "canary", "canary_hits", "ix_attempts_canary"


def upgrade() -> None:
    op.drop_index(_OLD_INDEX, table_name="attempts")
    with op.batch_alter_table("attempts") as batch:
        batch.alter_column(_OLD, new_column_name="marker")
        batch.alter_column(_OLD_HITS, new_column_name="marker_hits")
    op.create_index("ix_attempts_marker", "attempts", ["marker"])


def downgrade() -> None:
    op.drop_index("ix_attempts_marker", table_name="attempts")
    with op.batch_alter_table("attempts") as batch:
        batch.alter_column("marker", new_column_name=_OLD)
        batch.alter_column("marker_hits", new_column_name=_OLD_HITS)
    op.create_index(_OLD_INDEX, "attempts", [_OLD])
