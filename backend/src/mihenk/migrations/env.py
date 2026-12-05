"""Alembic ortamı. Bağlantı adresi `MIHENK_DATABASE_URL` ortam değişkeninden okunur."""

from __future__ import annotations

import os

from alembic import context
from sqlalchemy import engine_from_config, pool

import mihenk  # noqa: F401 - Windows için SQLAlchemy ayarını uygular
from mihenk.db import Base

config = context.config
url = config.get_main_option("sqlalchemy.url") or os.environ.get("MIHENK_DATABASE_URL", "")
if not url:
    raise RuntimeError("MIHENK_DATABASE_URL tanımlı değil")
config.set_main_option("sqlalchemy.url", url)
target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
