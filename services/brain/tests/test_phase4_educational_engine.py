"""Phase 4 tests: scripted diagnostic tiers, profiles, lectures, interruptions, assessments."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from alembic.config import Config
from httpx import ASGITransport, AsyncClient

from alembic import command
from app.core.config import get_settings
from app.db.session import get_session_factory, reset_db_engine
from app.edu.assessment_engine import generate_assessment_for_subject
from app.edu.diagnostic_evaluator import advance_diagnostic_turn, evaluate_diagnostic_answer
from app.main import create_app


@pytest.fixture()
def isolated_edu_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db_file = tmp_path / "phase4_test.db"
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


def test_scripted_diagnostic_branches_all_four_answer_types() -> None:
    adv = evaluate_diagnostic_answer(
        subject="aerospace_engineering",
        topic="Orbital Transfer",
        step=1,
        max_steps=5,
        student_text=(
            "Using the vis-viva equation and conservation of angular momentum, "
            "speed decreases at apoapsis."
        ),
        history=[],
    )
    assert adv.evaluation_tier == "correct_advanced"
    assert adv.difficulty_delta == 1

    partial = evaluate_diagnostic_answer(
        subject="aerospace_engineering",
        topic="Orbital Transfer",
        step=2,
        max_steps=5,
        student_text="Gravity pulls harder closer to Earth so it moves faster there.",
        history=[],
    )
    assert partial.evaluation_tier == "partial"
    assert partial.difficulty_delta == 0

    wrong = evaluate_diagnostic_answer(
        subject="aerospace_engineering",
        topic="Orbital Transfer",
        step=3,
        max_steps=5,
        student_text="Orbital speed stays constant at every radius around Earth.",
        history=[],
    )
    assert wrong.evaluation_tier == "wrong"
    assert wrong.difficulty_delta == -1
    assert wrong.identified_gaps

    unk = evaluate_diagnostic_answer(
        subject="aerospace_engineering",
        topic="Orbital Transfer",
        step=4,
        max_steps=5,
        student_text="I don't know",
        history=[],
    )
    assert unk.evaluation_tier == "unknown"
    assert unk.difficulty_delta == -1
    assert unk.next_question_text is not None


async def test_diagnostic_completion_persists_subject_isolated_profile(
    isolated_edu_db: Path,
) -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Bootstrap user via profile endpoint
        hist_res = await client.get("/api/v1/profiles/cognitive/history")
        assert hist_res.status_code == 200
        assert hist_res.json()["current_knowledge_level"] == "foundational"

    factory = get_session_factory()
    async with factory() as session:
        # Turn 1 initiates diagnostic
        o1 = await advance_diagnostic_turn(
            session,
            conversation_id="c-diag",
            user_id="local-student",
            subject="aerospace_engineering",
            topic="Hohmann Orbits",
            user_text="Teach me Hohmann orbits",
        )
        assert o1.state.active is True

        # Two consecutive advanced answers finish early and calibrate to university
        o2 = await advance_diagnostic_turn(
            session,
            conversation_id="c-diag",
            user_id="local-student",
            subject="aerospace_engineering",
            topic="Hohmann Orbits",
            user_text="Vis-viva gives v^2 = mu*(2/r - 1/a).",
        )
        assert o2.state.active is True
        o3 = await advance_diagnostic_turn(
            session,
            conversation_id="c-diag",
            user_id="local-student",
            subject="aerospace_engineering",
            topic="Hohmann Orbits",
            user_text=(
                "Conservation of angular momentum and specific mechanical energy "
                "dictate transfer ellipse."
            ),
        )
        assert o3.state.active is False
        assert o3.determined_level == "university"
        await session.commit()

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        aero = await client.get("/api/v1/profiles/cognitive/aerospace_engineering")
        hist = await client.get("/api/v1/profiles/cognitive/history")
        assert aero.json()["current_knowledge_level"] == "university"
        # History remains untouched and isolated!
        assert hist.json()["current_knowledge_level"] == "foundational"

        deleted = await client.delete("/api/v1/profiles/cognitive/history")
        assert deleted.status_code == 204


async def test_lecture_interruption_assessment_and_voice_stt(isolated_edu_db: Path) -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Direct mode produces adaptive lecture + section 16 assessment
        stream_res = await client.post(
            "/api/v1/chat/stream",
            json={
                "mode": "direct",
                "message_text": "Teach me Earth escape velocity.",
                "input_type": "text",
                "visuals_enabled": True,
                "declared_level": "Junior physics student",
                "attachment_ids": [],
            },
        )
        assert stream_res.status_code == 200
        blocks = stream_res.text.strip().split("\n\n")
        final_line = [ln for ln in blocks[-1].splitlines() if ln.startswith("data: ")][0]
        final_payload = json.loads(final_line[6:])
        conv_id = final_payload["conversation"]["id"]
        ws_blocks = final_payload["response"]["visual_workspace"]["blocks"]
        assess_blocks = [b for b in ws_blocks if b["type"] == "assessment_prompt"]
        assert len(assess_blocks) == 1
        q_meta = assess_blocks[0]["content"]
        assert q_meta["format"] == "numerical_derivation"

        # Anchored interruption on the governing equation block
        int_res = await client.post(
            "/api/v1/chat/stream",
            json={
                "conversation_id": conv_id,
                "mode": "direct",
                "message_text": "Make this equation simpler to visualize.",
                "input_type": "text",
                "visuals_enabled": True,
                "attachment_ids": [],
                "interrupt_context": {
                    "target_block_id": "blk_s6",
                    "target_label": "Governing Equation",
                    "target_type": "equation",
                    "excerpt": r"v^2 = \mu (2/r - 1/a)",
                    "action": "simpler",
                },
            },
        )
        assert int_res.status_code == 200
        assert "Simpler Intuitive Explanation" in int_res.text

        # Submit assessment answer verified by SciPy
        grade = await client.post(
            "/api/v1/assessments/submit",
            json={
                "conversation_id": conv_id,
                "question_id": q_meta["question_id"],
                "subject": q_meta["subject"],
                "topic": q_meta["topic"],
                "format": q_meta["format"],
                "answer_text": (
                    "11.186 km/s because spacecraft mass cancels on both sides of energy balance."
                ),
                "input_type": "text",
            },
        )
        assert grade.status_code == 200
        g_body = grade.json()
        assert g_body["passed"] is True
        assert g_body["score"] == 1.0
        assert len(g_body["updated_profile"]["assessment_results"]) == 1

        # History subject uses essay assessment format (not forced numerical)
        hist_q = generate_assessment_for_subject("history", "Apollo Program")
        assert hist_q.format == "essay"
        assert hist_q.max_length_chars == 2500

        # Voice STT returns honest mock notice when unconfigured and rejects empty file
        stt = await client.post(
            "/api/v1/voice/transcribe",
            files={"file": ("clip.webm", b"RIFF0000", "audio/webm")},
        )
        assert stt.status_code == 200
        assert stt.json()["is_mock"] is True
        assert stt.json()["transcript"] == ""
