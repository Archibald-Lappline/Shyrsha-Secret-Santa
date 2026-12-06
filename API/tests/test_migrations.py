import os
import subprocess
import sys
from pathlib import Path

from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from sqlalchemy import create_engine

from app.domain.models import Base

ROOT = Path(__file__).resolve().parents[1]


def alembic(db_url: str, *args: str) -> str:
    env = {**os.environ, "DATABASE_URL": db_url}
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args], cwd=ROOT, env=env, check=True, capture_output=True, text=True
    ).stdout


def test_migrations_match_models(tmp_path):
    db_file = (tmp_path / "m.db").as_posix()
    alembic(f"sqlite+aiosqlite:///{db_file}", "upgrade", "head")

    engine = create_engine(f"sqlite:///{db_file}")
    with engine.connect() as conn:
        diff = compare_metadata(MigrationContext.configure(conn, opts={"compare_type": True}), Base.metadata)
    engine.dispose()
    assert diff == [], f"models and migrations differ: {diff}"

    alembic(f"sqlite+aiosqlite:///{db_file}", "downgrade", "base")


def test_postgres_sql_renders():
    out = alembic("postgresql+asyncpg://u:p@localhost/db", "upgrade", "head", "--sql")
    assert "CREATE TABLE users" in out and "alembic_version" in out and "JSONB" in out
