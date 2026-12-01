"""Phase 5 Brain tests: simulation endpoints, asset persistence, and lecture viz embedding."""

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
def isolated_viz_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db_file = tmp_path / "phase5_test.db"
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


async def test_simulation_examples_and_recompute_endpoints(isolated_viz_db: Path) -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        ex_res = await client.get("/api/v1/simulations/examples")
        assert ex_res.status_code == 200
        examples = ex_res.json()
        assert len(examples) == 3
        assert {item["sim_3d"]["sim_type"] for item in examples} == {
            "projectile_motion",
            "two_body_orbit",
            "vector_field",
        }

        c1 = await client.post(
            "/api/v1/simulations/compute",
            json={
                "sim_type": "projectile_motion",
                "params": {"v0": 35.0, "angle_deg": 45.0, "drag_coeff": 0.0},
            },
        )
        c2 = await client.post(
            "/api/v1/simulations/compute",
            json={
                "sim_type": "projectile_motion",
                "params": {"v0": 70.0, "angle_deg": 45.0, "drag_coeff": 0.0},
            },
        )
        c_drag = await client.post(
            "/api/v1/simulations/compute",
            json={"sim_type": "projectile_motion", "params": {"v0": 70.0, "angle_deg": 45.0}},
        )
        assert c1.status_code == 200 and c2.status_code == 200 and c_drag.status_code == 200
        assert c2.json()["sim_3d"]["computed_metrics"]["range_m"] > (
            c1.json()["sim_3d"]["computed_metrics"]["range_m"] * 2.5
        )
        assert (
            c_drag.json()["sim_3d"]["computed_metrics"]["range_m"]
            < c2.json()["sim_3d"]["computed_metrics"]["range_m"]
        )


async def test_lecture_embeds_2d_and_3d_blocks_for_orbital_topic(isolated_viz_db: Path) -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        res = await client.post(
            "/api/v1/chat/stream",
            json={
                "mode": "direct",
                "message_text": "Simulate a two-body Keplerian orbit.",
                "input_type": "text",
                "visuals_enabled": True,
                "declared_level": "Engineering undergraduate",
                "attachment_ids": [],
            },
        )
        assert res.status_code == 200
        blocks = res.text.strip().split("\n\n")
        final_line = [ln for ln in blocks[-1].splitlines() if ln.startswith("data: ")][0]
        ws_blocks = json.loads(final_line[6:])["response"]["visual_workspace"]["blocks"]
        block_types = {b["type"] for b in ws_blocks}
        assert "diagram_2d" in block_types
        assert "simulation_3d" in block_types
