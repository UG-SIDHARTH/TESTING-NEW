"""Health and Phase 1 end-to-end round-trip verification routes."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated

from apollon_schemas import (
    DualChannelMetadata,
    DualChannelResponse,
    HealthDatabaseStatus,
    HealthRoundtripResponse,
    VisualWorkspace,
    VoiceScript,
    VoiceSegment,
    WorkspaceBlock,
)
from fastapi import APIRouter, Depends, Query
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.db.session import get_db_session

router = APIRouter(tags=["health"])
DbSessionDep = Annotated[AsyncSession, Depends(get_db_session)]
SettingsDep = Annotated[Settings, Depends(get_settings)]


async def _inspect_database(session: AsyncSession) -> tuple[HealthDatabaseStatus, str | None]:
    dialect = session.bind.dialect.name if session.bind is not None else "unknown"
    connected = False
    tables_count = 0
    alembic_revision: str | None = None

    try:
        await session.execute(text("SELECT 1"))
        connected = True

        if dialect == "sqlite":
            tables_res = await session.execute(
                text(
                    "SELECT COUNT(*) FROM sqlite_master "
                    "WHERE type='table' AND name NOT LIKE 'sqlite_%' AND name != 'alembic_version'"
                )
            )
            tables_count = int(tables_res.scalar_one() or 0)
        else:
            tables_res = await session.execute(
                text(
                    "SELECT COUNT(*) FROM information_schema.tables "
                    "WHERE table_schema = 'public' AND table_name != 'alembic_version'"
                )
            )
            tables_count = int(tables_res.scalar_one() or 0)

        try:
            rev_res = await session.execute(text("SELECT version_num FROM alembic_version LIMIT 1"))
            alembic_revision = rev_res.scalar_one_or_none()
        except SQLAlchemyError:
            alembic_revision = None
    except SQLAlchemyError:
        connected = False

    return (
        HealthDatabaseStatus(
            dialect=dialect,
            connected=connected,
            tables_count=tables_count,
        ),
        alembic_revision,
    )


def _verify_dual_channel_contract() -> bool:
    sample = DualChannelResponse(
        response_id="health-sample-resp",
        conversation_id="health-sample-conv",
        message_id="health-sample-msg",
        mode="quick",
        strategy="INSTANT",
        voice_script=VoiceScript(
            text="System health check verified.",
            segments=[
                VoiceSegment(
                    id="seg_1",
                    text="System health check verified.",
                    target_block_id="blk_1",
                )
            ],
            estimated_duration_sec=2.0,
        ),
        visual_workspace=VisualWorkspace(
            title="Health Contract Check",
            blocks=[
                WorkspaceBlock(
                    id="blk_1",
                    type="markdown",
                    content={"text": "Schema contract active."},
                )
            ],
            citations=[],
        ),
        metadata=DualChannelMetadata(
            organs_used=[],
            verification_status="conceptual",
            latency_ms=0,
        ),
    )
    return sample.schema_version == "1.0.0"


@router.get("/health")
async def liveness() -> dict[str, str]:
    """Lightweight liveness probe."""
    return {"status": "ok", "service": "apollon-brain"}


@router.get("/api/v1/health/roundtrip", response_model=HealthRoundtripResponse)
async def health_roundtrip(
    session: DbSessionDep,
    settings: SettingsDep,
    echo: str = Query(default="apollon-phase1", max_length=64),
) -> HealthRoundtripResponse:
    """Verify live backend, DB connectivity, Alembic migrations, and schema validation."""
    db_status, alembic_revision = await _inspect_database(session)
    schema_valid = _verify_dual_channel_contract()
    migrations_applied = bool(alembic_revision) and db_status.tables_count >= 14

    checks = {
        "api_reachable": True,
        "db_connected": db_status.connected,
        "migrations_applied": migrations_applied,
        "schema_contract_valid": schema_valid,
    }
    overall_status = "ok" if all(checks.values()) else "degraded"

    return HealthRoundtripResponse(
        status=overall_status,
        service=settings.app_name,
        environment=settings.app_env,
        database=db_status,
        alembic_revision=alembic_revision,
        schema_contract_version="1.0.0",
        timestamp_utc=datetime.now(UTC).isoformat(),
        roundtrip_echo=echo,
        checks=checks,
    )
