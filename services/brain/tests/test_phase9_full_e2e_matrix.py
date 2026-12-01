"""Phase 9: Comprehensive Spec §12 Phase 10 end-to-end scenario matrix verification."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

from alembic import command
from app.brain import BrainOrchestrator
from app.core.cache import reset_all_caches
from app.core.config import Settings, get_settings
from app.core.rate_limit import reset_rate_limiter
from app.db.models import Profile, User
from app.db.session import get_session_factory, reset_db_engine
from app.main import create_app
from app.organs import (
    CppComputeAdapter,
    GeminiAdapter,
    GptOssAdapter,
    OllamaAdapter,
    PerplexityAdapter,
    SciPyVerifierAdapter,
)


def _extract_final_sse(sse_text: str) -> dict:
    blocks = sse_text.strip().split("\n\n")
    for block in reversed(blocks):
        lines = [ln for ln in block.splitlines() if ln.startswith("data: ")]
        if lines and "event: final" in block:
            return json.loads(lines[0][6:])
    last_lines = [ln for ln in blocks[-1].splitlines() if ln.startswith("data: ")]
    return json.loads(last_lines[0][6:])


@pytest.fixture()
def isolated_e2e_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db_file = tmp_path / "phase9_e2e.db"
    db_url = f"sqlite+aiosqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("ALLOW_MOCK_PROVIDERS", "true")
    monkeypatch.setenv("JWT_SECRET_KEY", "phase9-e2e-verification-secret-key-32bytes")
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("RATE_LIMIT_AUTH_PER_MIN", "200")
    monkeypatch.setenv("RATE_LIMIT_API_PER_MIN", "500")
    get_settings.cache_clear()
    reset_rate_limiter()
    reset_all_caches()
    reset_db_engine()

    brain_dir = Path(__file__).resolve().parents[1]
    alembic_cfg = Config(str(brain_dir / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(brain_dir / "alembic"))
    alembic_cfg.set_main_option("sqlalchemy.url", db_url)
    command.upgrade(alembic_cfg, "head")
    yield db_file
    reset_rate_limiter()
    reset_all_caches()
    reset_db_engine()
    get_settings.cache_clear()


@pytest.mark.asyncio
async def test_phase9_scenarios_01_through_17_learning_assessment_and_share(
    isolated_e2e_db: Path,
) -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. New user opens app: healthy DB, empty history, social protected
        health = await client.get("/api/v1/health/roundtrip")
        assert health.status_code == 200 and health.json()["checks"]["api_reachable"] is True
        convs = await client.get("/api/v1/conversations")
        assert convs.status_code == 200 and convs.json() == []
        assert (await client.get("/api/v1/social/chats")).status_code == 401

        # 2 & 6. Simple conceptual question + Instant answer (Quick mode)
        quick_res = await client.post(
            "/api/v1/chat/stream",
            json={
                "mode": "quick",
                "message_text": "What is specific orbital energy intuitively?",
                "input_type": "text",
                "visuals_enabled": True,
                "attachment_ids": [],
            },
        )
        assert quick_res.status_code == 200
        quick_final = _extract_final_sse(quick_res.text)
        assert quick_final["response"]["strategy"] == "INSTANT"

        # 7. Theoretical explanation (Theory mode excludes 3D sims and Manim)
        theory_res = await client.post(
            "/api/v1/chat/stream",
            json={
                "mode": "theory",
                "message_text": "Derive the vis-viva equation conceptually and mathematically.",
                "input_type": "text",
                "visuals_enabled": True,
                "attachment_ids": [],
            },
        )
        assert theory_res.status_code == 200
        theory_final = _extract_final_sse(theory_res.text)
        assert theory_final["response"]["strategy"] == "ASK"
        theory_types = {b["type"] for b in theory_final["response"]["visual_workspace"]["blocks"]}
        assert "simulation_3d" not in theory_types

        # 3, 5, 8, 9. Advanced problem + skip diagnostic (Direct mode) + 2D diagram + 3D sim
        direct_res = await client.post(
            "/api/v1/chat/stream",
            json={
                "mode": "direct",
                "message_text": "Compute a two-body Keplerian Hohmann transfer orbit with 3D sim.",
                "input_type": "text",
                "visuals_enabled": True,
                "declared_level": "BSc Aerospace",
                "attachment_ids": [],
            },
        )
        assert direct_res.status_code == 200
        direct_final = _extract_final_sse(direct_res.text)
        direct_resp = direct_final["response"]
        direct_conv_id = direct_final["conversation"]["id"]
        assert direct_resp["visual_workspace"]["diagnostic_state"]["status"] == "skipped"
        assert direct_resp["metadata"]["verification_status"] in ("scipy_verified", "cpp_verified")
        direct_types = {b["type"] for b in direct_resp["visual_workspace"]["blocks"]}
        assert "diagram_2d" in direct_types
        assert "simulation_3d" in direct_types

        # 10. Student adjusts simulation variables via SciPy/C++ recompute
        sim_v1 = await client.post(
            "/api/v1/simulations/compute",
            json={
                "sim_type": "two_body_orbit",
                "params": {"r_periapsis_km": 7000.0, "speed_factor": 1.0},
            },
        )
        sim_v2 = await client.post(
            "/api/v1/simulations/compute",
            json={
                "sim_type": "two_body_orbit",
                "params": {"r_periapsis_km": 7000.0, "speed_factor": 1.25},
            },
        )
        assert sim_v1.status_code == 200 and sim_v2.status_code == 200
        assert (
            sim_v2.json()["sim_3d"]["computed_metrics"]["eccentricity"]
            > sim_v1.json()["sim_3d"]["computed_metrics"]["eccentricity"] + 0.3
        )

        # 11 & 12. Student interrupts lecture & asks about an equation
        eq_interrupt = await client.post(
            "/api/v1/chat/stream",
            json={
                "conversation_id": direct_conv_id,
                "mode": "direct",
                "message_text": "What units and meaning does mu have in this equation?",
                "input_type": "text",
                "visuals_enabled": True,
                "interrupt_context": {
                    "target_block_id": "blk_s6",
                    "target_label": "Governing Equation",
                    "target_type": "equation",
                    "excerpt": "v^2 = mu * (2/r - 1/a)",
                    "action": "variable",
                },
                "attachment_ids": [],
            },
        )
        assert eq_interrupt.status_code == 200
        int_final = _extract_final_sse(eq_interrupt.text)
        assert (
            "Clarification: Governing Equation"
            in int_final["response"]["visual_workspace"]["title"]
        )

        # 4. Student completes adaptive diagnostic interview in Masterclass mode
        m1 = await client.post(
            "/api/v1/chat/stream",
            json={
                "mode": "masterclass",
                "message_text": "Teach me Keplerian orbital mechanics from scratch.",
                "input_type": "text",
                "visuals_enabled": True,
                "attachment_ids": [],
            },
        )
        assert m1.status_code == 200
        m1_final = _extract_final_sse(m1.text)
        m_conv_id = m1_final["conversation"]["id"]
        assert m1_final["response"]["visual_workspace"]["diagnostic_state"]["active"] is True

        m2 = await client.post(
            "/api/v1/chat/stream",
            json={
                "conversation_id": m_conv_id,
                "mode": "masterclass",
                "message_text": "Vis-viva equation links orbital speed with 1/r potential energy.",
                "input_type": "text",
                "visuals_enabled": True,
                "attachment_ids": [],
            },
        )
        assert m2.status_code == 200
        assert (
            _extract_final_sse(m2.text)["response"]["visual_workspace"]["diagnostic_state"][
                "question_index"
            ]
            == 2
        )

        m3 = await client.post(
            "/api/v1/chat/stream",
            json={
                "conversation_id": m_conv_id,
                "mode": "masterclass",
                "message_text": "Conservation of angular momentum keeps r cross v invariant.",
                "input_type": "text",
                "visuals_enabled": True,
                "attachment_ids": [],
            },
        )
        assert m3.status_code == 200
        m3_final = _extract_final_sse(m3.text)
        m3_diag = m3_final["response"]["visual_workspace"]["diagnostic_state"]
        assert m3_diag["status"] == "completed"
        assert m3_diag["active"] is False

        # 13. Student submits voice question
        voice_stt = await client.post(
            "/api/v1/voice/transcribe",
            files={"file": ("question.wav", b"RIFF\x24\x00\x00\x00WAVEfmt ", "audio/wav")},
        )
        assert voice_stt.status_code == 200
        voice_turn = await client.post(
            "/api/v1/chat/stream",
            json={
                "conversation_id": direct_conv_id,
                "mode": "direct",
                "message_text": "Voice check: compare delta-v at periapsis and apoapsis.",
                "input_type": "voice",
                "visuals_enabled": True,
                "attachment_ids": [],
            },
        )
        assert voice_turn.status_code == 200
        assert _extract_final_sse(voice_turn.text)["user_message"]["input_type"] == "voice"

        # 14. Student uploads valid academic document and references it
        doc_up = await client.post(
            "/api/v1/assets/upload",
            files={"file": ("orbital_notes.pdf", b"%PDF-1.7\n1 0 obj\n%%EOF", "application/pdf")},
        )
        assert doc_up.status_code == 201
        asset_id = doc_up.json()["asset_id"]
        doc_turn = await client.post(
            "/api/v1/chat/stream",
            json={
                "conversation_id": direct_conv_id,
                "mode": "direct",
                "message_text": "Summarize this orbital handout.",
                "input_type": "document",
                "visuals_enabled": False,
                "attachment_ids": [asset_id],
            },
        )
        assert doc_turn.status_code == 200
        assert (
            _extract_final_sse(doc_turn.text)["user_message"]["attachments"][0]["asset_id"]
            == asset_id
        )

        # 15. Student completes knowledge assessment
        q_gen = await client.get(
            "/api/v1/assessments/generate?subject=aerospace_engineering&topic=Hohmann%20Transfer"
        )
        assert q_gen.status_code == 200
        q_obj = q_gen.json()
        sub = await client.post(
            "/api/v1/assessments/submit",
            json={
                "conversation_id": direct_conv_id,
                "question_id": q_obj["id"],
                "subject": q_obj["subject"],
                "topic": q_obj["topic"],
                "format": q_obj["format"],
                "answer_text": (
                    "11.186 km/s from conservation of energy and orbital momentum invariance."
                ),
                "input_type": "text",
            },
        )
        assert sub.status_code == 200
        assert sub.json()["passed"] is True

        # 16 & 17. Student shares complete learning session and recipient opens read-only view
        reg_a = await client.post(
            "/api/v1/auth/register",
            json={
                "username": "e2e_alice",
                "email": "e2e_alice@apollon.test",
                "password": "StrongPassword!123",
                "display_name": "E2E Alice",
            },
        )
        reg_b = await client.post(
            "/api/v1/auth/register",
            json={
                "username": "e2e_bob",
                "email": "e2e_bob@apollon.test",
                "password": "StrongPassword!123",
                "display_name": "E2E Bob",
            },
        )
        tok_a = reg_a.json()["access_token"]
        tok_b = reg_b.json()["access_token"]
        bob_id = reg_b.json()["user"]["id"]

        alice_study = await client.post(
            "/api/v1/chat/stream",
            headers={"Authorization": f"Bearer {tok_a}"},
            json={
                "mode": "direct",
                "message_text": "Simulate two-body Keplerian orbital transfer.",
                "input_type": "text",
                "visuals_enabled": True,
                "attachment_ids": [],
            },
        )
        alice_conv_id = _extract_final_sse(alice_study.text)["conversation"]["id"]
        room = await client.post(
            "/api/v1/social/chats/direct",
            headers={"Authorization": f"Bearer {tok_a}"},
            json={"target_user_id": bob_id},
        )
        chat_id = room.json()["id"]

        shared = await client.post(
            "/api/v1/share/sessions",
            headers={"Authorization": f"Bearer {tok_a}"},
            json={"conversation_id": alice_conv_id, "target_chat_id": chat_id, "confirmed": True},
        )
        assert shared.status_code == 201
        shared_id = shared.json()["id"]

        bob_open = await client.get(
            f"/api/v1/share/sessions/{shared_id}",
            headers={"Authorization": f"Bearer {tok_b}"},
        )
        assert bob_open.status_code == 200
        assert bob_open.json()["read_only"] is True
        snap_blocks = {
            b["type"]
            for m in bob_open.json()["snapshot"]["messages"]
            if m["role"] == "assistant" and m["dual_channel"]
            for b in m["dual_channel"]["visual_workspace"]["blocks"]
        }
        assert "diagram_2d" in snap_blocks and "simulation_3d" in snap_blocks


@pytest.mark.asyncio
async def test_phase9_scenarios_18_through_23_messaging_cap_and_failures(
    isolated_e2e_db: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # 18. Private 1:1 messaging over WebSockets + 19. 200-member group cap
    app = create_app()
    with TestClient(app) as client:
        r_a = client.post(
            "/api/v1/auth/register",
            json={
                "username": "p9_u1",
                "email": "p9_u1@apollon.test",
                "password": "StrongPassword!123",
                "display_name": "P9 One",
            },
        )
        r_b = client.post(
            "/api/v1/auth/register",
            json={
                "username": "p9_u2",
                "email": "p9_u2@apollon.test",
                "password": "StrongPassword!123",
                "display_name": "P9 Two",
            },
        )
        r_c = client.post(
            "/api/v1/auth/register",
            json={
                "username": "p9_u201",
                "email": "p9_u201@apollon.test",
                "password": "StrongPassword!123",
                "display_name": "P9 201",
            },
        )
        t_a = r_a.json()["access_token"]
        t_b = r_b.json()["access_token"]
        id_b = r_b.json()["user"]["id"]
        id_201 = r_c.json()["user"]["id"]

        direct = client.post(
            "/api/v1/social/chats/direct",
            headers={"Authorization": f"Bearer {t_a}"},
            json={"target_user_id": id_b},
        )
        c_id = direct.json()["id"]
        with (
            client.websocket_connect(f"/ws/social?token={t_a}") as ws_a,
            client.websocket_connect(f"/ws/social?token={t_b}") as ws_b,
        ):
            ws_a.send_text(json.dumps({"type": "send_message", "chat_id": c_id, "body": "P9 DM"}))
            assert ws_b.receive_json()["message"]["body"] == "P9 DM"
            assert ws_a.receive_json()["type"] == "chat_message"

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as async_c:
        seed_ids: list[str] = []
        factory = get_session_factory()
        async with factory() as session:
            for idx in range(1, 199):
                uid = f"p9-seed-{idx:03d}"
                seed_ids.append(uid)
                session.add(
                    User(
                        id=uid,
                        username=f"p9_m_{idx:03d}",
                        email=f"p9_m_{idx:03d}@apollon.test",
                        password_hash="seeded",
                        is_active=True,
                    )
                )
                session.add(
                    Profile(
                        user_id=uid,
                        display_name=f"Member {idx}",
                        bio="",
                        description="",
                        academic_status="Student",
                        educational_interests=[],
                        research_interests=[],
                        privacy_settings={
                            "discoverable": True,
                            "allow_messages_from": "everyone",
                            "allow_session_shares": True,
                        },
                    )
                )
            await session.commit()

        grp = await async_c.post(
            "/api/v1/social/groups",
            headers={"Authorization": f"Bearer {t_a}"},
            json={
                "name": "P9 200-Limit Seminar",
                "description": "Cap check",
                "member_ids": seed_ids,
            },
        )
        assert grp.status_code == 201 and grp.json()["member_count"] == 199
        grp_id = grp.json()["group_id"]
        assert (
            await async_c.post(
                f"/api/v1/social/groups/{grp_id}/members",
                headers={"Authorization": f"Bearer {t_a}"},
                json={"user_id": id_b},
            )
        ).status_code == 201
        assert (
            await async_c.post(
                f"/api/v1/social/groups/{grp_id}/members",
                headers={"Authorization": f"Bearer {t_a}"},
                json={"user_id": id_201},
            )
        ).status_code == 409

    # 20 & 21. No internet / AI provider down
    def offline_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("Network lost", request=request)

    off_tx = httpx.MockTransport(offline_handler)
    strict = Settings(
        allow_mock_providers=False,
        gpt_oss_base_url="https://down.invalid/v1",
        gpt_oss_api_key="test",
        perplexity_api_key="test",
        gemini_api_key="test",
    )
    orch = BrainOrchestrator(
        settings=strict,
        adapters={
            "ollama": OllamaAdapter(strict, transport=off_tx),
            "gpt_oss": GptOssAdapter(strict, transport=off_tx),
            "perplexity": PerplexityAdapter(strict, transport=off_tx),
            "gemini": GeminiAdapter(strict, transport=off_tx),
            "scipy": SciPyVerifierAdapter(),
            "cpp": CppComputeAdapter(),
        },
    )
    degraded = await orch.run_turn(
        conversation_id="p9-outage",
        user_id="local-student",
        mode="quick",
        user_text="Calculate circular orbital speed at 7000 km.",
        visuals_enabled=False,
    )
    assert "gpt_oss:failed" in degraded.metadata.degraded_components
    assert degraded.metadata.mocked_providers == []

    # 22. Visualization failure does not destroy lecture
    monkeypatch.setattr(
        "app.brain.orchestrator.build_sim_blocks_for_topic",
        lambda _t: (_ for _ in ()).throw(RuntimeError("Viz worker offline")),
    )
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as async_c:
        viz_fail = await async_c.post(
            "/api/v1/chat/stream",
            json={
                "mode": "direct",
                "message_text": "Simulate two-body Keplerian orbit.",
                "input_type": "text",
                "visuals_enabled": True,
                "attachment_ids": [],
            },
        )
        assert viz_fail.status_code == 200
        viz_final = _extract_final_sse(viz_fail.text)
        assert any(
            "visualization:Viz worker offline" in item
            for item in viz_final["response"]["metadata"]["degraded_components"]
        )
        conv_id_saved = viz_final["conversation"]["id"]

    # 23. App reopened after interruption preserves conversation history
    reopened_app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=reopened_app), base_url="http://test"
    ) as fresh_c:
        reopened = await fresh_c.get(f"/api/v1/conversations/{conv_id_saved}")
        assert reopened.status_code == 200
        assert len(reopened.json()["messages"]) == 2
