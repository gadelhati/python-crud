from logging.config import fileConfig

from sqlalchemy import text
from sqlalchemy.engine import make_url

import app.models  # noqa: F401
from alembic import context
from app.config import settings
from app.database import engine
from app.models.base import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def run_migrations_offline():
    database_backend = make_url(settings.database_url).get_backend_name()

    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
        version_table_schema=(
            settings.database_schema if database_backend == "postgresql" else None
        ),
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    with engine.connect() as connection:
        database_backend = connection.dialect.name

        if database_backend == "postgresql":
            schema = settings.database_schema
            connection.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{schema}"'))
            connection.execute(text(f'SET search_path TO "{schema}"'))

        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,
            version_table_schema=(
                settings.database_schema if database_backend == "postgresql" else None
            ),
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
