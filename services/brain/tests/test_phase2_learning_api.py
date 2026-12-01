"""Phase 2 tests: persistent conversations, uploads, SSE streaming, and 4 learning modes."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from alembic.config import Config
from httpx import ASGITransport, AsyncClient

from alembic import command
from app.core.config import get_settings
from app.db.session import reset_db_engine
from app.main import create_app


@pytest.fixture()
def isolated_brain_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db_file = tmp_path / "phase2_test.db"
    db_url = f"sqlite+aiosqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    get_settings.cache_clear()
    reset_db_engine()

    brain_dir = Path(__file__).resolve().parents[1]
    alembic_cfg = Config(str(brain_dir / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(brain_dir / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")
    yield tmp_path
    reset_db_engine()
    get_settings.cache_clear()


def _parse_sse(raw_body: str) -> list[tuple[str, dict]]:
    events: list[tuple[str, dict]] = []
    for block in raw_body.strip().split("\n\n"):
        if not block.strip():
            continue
        ev_name = "message"
        data_line = "{}"
        for line in block.splitlines():
            if line.startswith("event: "):
                ev_name = line[7:].strip()
            elif line.startswith("data: "):
                data_line = line[6:].strip()
        events.append((ev_name, json.loads(data_line)))
    return events


async def test_conversation_crud_and_search(isolated_brain_env: Path) -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        c1 = await client.post(
            "/api/v1/conversations",
            json={"title": "Orbital Transfer", "mode": "masterclass"},
        )
        assert c1.status_code == 201
        conv_id = c1.json()["id"]

        c2 = await client.post(
            "/api/v1/conversations",
            json={"title": "Thermodynamics Entropy", "mode": "theory"},
        )
        assert c2.status_code == 201

        filtered = await client.get("/api/v1/conversations?q=Orbital")
        assert filtered.status_code == 200
        assert [item["id"] for item in filtered.json()] == [conv_id]

        renamed = await client.patch(
            f"/api/v1/conversations/{conv_id}",
            json={"title": "Hohmann Transfer Orbits"},
        )
        assert renamed.status_code == 200
        assert renamed.json()["title"] == "Hohmann Transfer Orbits"

        deleted = await client.delete(f"/api/v1/conversations/{conv_id}")
        assert deleted.status_code == 204

        missing = await client.get(f"/api/v1/conversations/{conv_id}")
        assert missing.status_code == 404


async def test_asset_upload_validation(
    isolated_brain_env: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import app.api.assets as assets_mod

    monkeypatch.setattr(assets_mod, "UPLOAD_ROOT", isolated_brain_env / "uploads")
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        ok_res = await client.post(
            "/api/v1/assets/upload",
            files={"file": ("notes.txt", b"F = m * a", "text/plain")},
        )
        assert ok_res.status_code == 201
        assert ok_res.json()["kind"] == "upload_doc"

        bad_type = await client.post(
            "/api/v1/assets/upload",
            files={"file": ("payload.exe", b"MZ...", "application/x-msdownload")},
        )
        assert bad_type.status_code == 415

        empty_res = await client.post(
            "/api/v1/assets/upload",
            files={"file": ("empty.txt", b"", "text/plain")},
        )
        assert empty_res.status_code == 400


@pytest.mark.parametrize(
    ("mode", "expected_strategy", "expected_diag_status"),
    [
        ("masterclass", "STUDY", "in_progress"),
        ("quick", "INSTANT", None),
        ("theory", "ASK", None),
        ("direct", "STUDY", "skipped"),
    ],
)
async def test_streaming_four_modes_and_persistence(
    isolated_brain_env: Path,
    mode: str,
    expected_strategy: str,
    expected_diag_status: str | None,
) -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        stream_res = await client.post(
            "/api/v1/chat/stream",
            json={
                "mode": mode,
                "message_text": "Explain Hohmann transfer delta-v equations.",
                "input_type": "text",
                "visuals_enabled": True,
                "declared_level": "Junior engineering student" if mode == "direct" else None,
                "attachment_ids": [],
            },
        )
        assert stream_res.status_code == 200
        events = _parse_sse(stream_res.text)
        event_names = [name for name, _ in events]
        assert event_names[0] == "meta"
        assert "status" in event_names
        assert "delta" in event_names
        assert event_names[-1] == "final"

        final_payload = events[-1][1]
        resp = final_payload["response"]
        assert resp["mode"] == mode
        assert resp["strategy"] == expected_strategy
        diag_state = resp["visual_workspace"]["diagnostic_state"]
        if expected_diag_status is None:
            assert diag_state is None
        else:
            assert diag_state["status"] == expected_diag_status

        conv_id = final_payload["conversation"]["id"]
        detail = await client.get(f"/api/v1/conversations/{conv_id}")
        assert detail.status_code == 200
        assert len(detail.json()["messages"]) == 2
