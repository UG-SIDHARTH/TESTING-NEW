"""Phase 1 tests: Alembic migrations, DB constraints, schemas, and health round trip."""

from __future__ import annotations

from pathlib import Path

import pytest
from alembic.config import Config
from apollon_schemas import VoiceScript
from httpx import ASGITransport, AsyncClient
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from alembic import command
from app.core.config import get_settings
from app.db.models import Follow, Group, User
from app.db.session import get_session_factory, reset_db_engine
from app.main import create_app


@pytest.fixture()
def migrated_sqlite_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db_file = tmp_path / "test_apollon.db"
    db_url = f"sqlite+aiosqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()
    reset_db_engine()

    brain_dir = Path(__file__).resolve().parents[1]
    alembic_cfg = Config(str(brain_dir / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(brain_dir / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")
    yield db_file
    reset_db_engine()
    get_settings.cache_clear()


async def test_alembic_creates_all_14_tables(migrated_sqlite_db: Path) -> None:
    factory = get_session_factory()
    async with factory() as session:
        res = await session.execute(
            text(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name != 'alembic_version'"
            )
        )
        tables = {row[0] for row in res.fetchall()}

    expected_tables = {
        "users",
        "profiles",
        "cognitive_profiles",
        "conversations",
        "messages",
        "diagnostics",
        "assets",
        "follows",
        "groups",
        "group_members",
        "chats",
        "shared_sessions",
        "chat_messages",
        "shared_session_access",
    }
    assert tables == expected_tables


async def test_health_roundtrip_endpoint(migrated_sqlite_db: Path) -> None:
    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        liveness = await client.get("/health")
        assert liveness.status_code == 200
        assert liveness.json()["status"] == "ok"

        roundtrip = await client.get("/api/v1/health/roundtrip?echo=phase1-check")
        assert roundtrip.status_code == 200
        body = roundtrip.json()
        assert body["status"] == "ok"
        assert body["roundtrip_echo"] == "phase1-check"
        assert body["database"]["connected"] is True
        assert body["database"]["dialect"] == "sqlite"
        assert body["database"]["tables_count"] == 14
        assert body["alembic_revision"] == "0001_initial_schema"
        assert body["checks"] == {
            "api_reachable": True,
            "db_connected": True,
            "migrations_applied": True,
            "schema_contract_valid": True,
        }


async def test_database_constraints_group_cap_and_no_self_follow(
    migrated_sqlite_db: Path,
) -> None:
    factory = get_session_factory()
    async with factory() as session:
        user = User(id="u-1", username="euler", email="euler@apollon.edu", password_hash="hashed")
        session.add(user)
        await session.commit()

        session.add(Follow(follower_id="u-1", following_id="u-1"))
        with pytest.raises(IntegrityError):
            await session.commit()
        await session.rollback()

        session.add(Group(id="g-1", name="Too Big", creator_id="u-1", max_members=201))
        with pytest.raises(IntegrityError):
            await session.commit()
        await session.rollback()


def test_voice_script_rejects_raw_latex() -> None:
    with pytest.raises(ValidationError):
        VoiceScript(
            text=r"The energy is $$\frac{1}{2} m v^2$$.",
            segments=[],
            estimated_duration_sec=3.0,
        )
