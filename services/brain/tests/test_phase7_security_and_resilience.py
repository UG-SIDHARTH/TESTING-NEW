"""Phase 7 tests: security, rate limit, validation, IDOR, logging, cache, and §12 failures."""

from __future__ import annotations

import json
import logging
from pathlib import Path

import httpx
import pytest
from alembic.config import Config
from httpx import ASGITransport, AsyncClient

from alembic import command
from app.brain import BrainOrchestrator
from app.core.cache import brain_response_cache, reset_all_caches
from app.core.config import Settings, get_settings
from app.core.logging_security import redact_sensitive_text
from app.core.rate_limit import reset_rate_limiter
from app.db.session import reset_db_engine
from app.main import create_app
from app.organs import (
    CppComputeAdapter,
    GeminiAdapter,
    GptOssAdapter,
    OllamaAdapter,
    PerplexityAdapter,
    SciPyVerifierAdapter,
)


@pytest.fixture()
def isolated_sec_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db_file = tmp_path / "phase7_sec.db"
    db_url = f"sqlite+aiosqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("ALLOW_MOCK_PROVIDERS", "true")
    monkeypatch.setenv("JWT_SECRET_KEY", "phase7-ultra-secret-signing-key-32bytes")
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaTestDummySecret1234567890")
    monkeypatch.setenv("RATE_LIMIT_ENABLED", "true")
    monkeypatch.setenv("RATE_LIMIT_AUTH_PER_MIN", "60")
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


async def _register(client: AsyncClient, username: str) -> dict[str, str]:
    res = await client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": f"{username}@apollon.test",
            "password": "StrongPassword!123",
            "display_name": username.title(),
        },
    )
    assert res.status_code == 201, res.text
    data = res.json()
    return {"token": data["access_token"], "id": data["user"]["id"]}


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_security_headers_and_zero_secret_exposure(
    isolated_sec_db: Path, caplog: pytest.LogCaptureFixture
) -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        health = await client.get("/api/v1/health/roundtrip")
        assert health.status_code == 200
        assert health.headers["x-content-type-options"] == "nosniff"
        assert health.headers["x-frame-options"] == "DENY"
        assert health.headers["referrer-policy"] == "no-referrer"

        brain_st = await client.get("/api/v1/brain/status")
        assert brain_st.status_code == 200
        alice = await _register(client, "sec_alice")
        me = await client.get("/api/v1/auth/me", headers=_auth(alice["token"]))
        assert me.status_code == 200

        combined = health.text + brain_st.text + me.text
        assert "AIzaTestDummySecret" not in combined
        assert "phase7-ultra-secret" not in combined
        assert "password_hash" not in combined

    # Secure logging filter scrubs tokens & keys from emitted logs
    with caplog.at_level(logging.INFO):
        logger = logging.getLogger("apollon.test")
        logger.info(
            "WS GET /ws/social?token=eyJhbGciOiJIUzI1NiJ9.secret "
            "Authorization: Bearer topsecret.jwt "
            "key=sk-proj1234567890abcd AIzaFakeSecretKey98765"
        )
    scrubbed_direct = redact_sensitive_text(
        '{"password": "MyPassword!1", "token": "abc"} Bearer secret.jwt.token'
    )
    assert "MyPassword!1" not in scrubbed_direct
    assert "secret.jwt.token" not in scrubbed_direct
    full_logs = "\n".join(r.getMessage() for r in caplog.records)
    assert "eyJhbGciOiJIUzI1NiJ9" not in full_logs
    assert "topsecret.jwt" not in full_logs
    assert "sk-proj1234567890abcd" not in full_logs
    assert "AIzaFakeSecretKey98765" not in full_logs


@pytest.mark.asyncio
async def test_rate_limiting_enforced_with_retry_after(
    isolated_sec_db: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("RATE_LIMIT_AUTH_PER_MIN", "3")
    get_settings.cache_clear()
    reset_rate_limiter()

    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        for idx in range(3):
            res = await client.post(
                "/api/v1/auth/login",
                json={"username_or_email": f"nobody_{idx}", "password": "wrong"},
            )
            assert res.status_code == 401

        blocked = await client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "nobody_4", "password": "wrong"},
        )
        assert blocked.status_code == 429
        assert "retry-after" in blocked.headers
        assert blocked.headers["x-ratelimit-limit"] == "3"


@pytest.mark.asyncio
async def test_file_magic_bytes_validation_and_access_control(isolated_sec_db: Path) -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        alice = await _register(client, "val_alice")
        bob = await _register(client, "val_bob")
        eve = await _register(client, "val_eve")

        # 1. Path traversal filename rejected
        bad_name = await client.post(
            "/api/v1/assets/upload",
            headers=_auth(alice["token"]),
            files={"file": ("../evil.png", b"\x89PNG\r\n\x1a\nfake", "image/png")},
        )
        assert bad_name.status_code == 400

        # 2. HTML/script payload disguised as PNG rejected via magic bytes
        spoof_png = await client.post(
            "/api/v1/assets/upload",
            headers=_auth(alice["token"]),
            files={"file": ("diagram.png", b"<script>alert(1)</script>", "image/png")},
        )
        assert spoof_png.status_code == 415

        # 3. Spoofed PDF without %PDF- signature rejected
        spoof_pdf = await client.post(
            "/api/v1/assets/upload",
            headers=_auth(alice["token"]),
            files={"file": ("paper.pdf", b"NOT_A_PDF_HEADER", "application/pdf")},
        )
        assert spoof_pdf.status_code == 415

        # 4. Script inside plain text file rejected
        xss_txt = await client.post(
            "/api/v1/assets/upload",
            headers=_auth(alice["token"]),
            files={"file": ("notes.txt", b"hello <script>steal()</script>", "text/plain")},
        )
        assert xss_txt.status_code == 415

        # 5. Valid PNG uploads cleanly and is owner-isolated
        valid_png = await client.post(
            "/api/v1/assets/upload",
            headers=_auth(alice["token"]),
            files={"file": ("orbit.png", b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR", "image/png")},
        )
        assert valid_png.status_code == 201
        asset_id = valid_png.json()["asset_id"]

        own_fetch = await client.get(f"/api/v1/assets/{asset_id}", headers=_auth(alice["token"]))
        assert own_fetch.status_code == 200
        other_fetch = await client.get(f"/api/v1/assets/{asset_id}", headers=_auth(bob["token"]))
        assert other_fetch.status_code == 403

        # 6. Cross-user conversation & chat isolation
        conv = await client.post(
            "/api/v1/conversations",
            headers=_auth(alice["token"]),
            json={"title": "Alice Private Study", "mode": "direct", "visuals_enabled": True},
        )
        assert conv.status_code == 201
        conv_id = conv.json()["id"]
        assert (
            await client.get(f"/api/v1/conversations/{conv_id}", headers=_auth(bob["token"]))
        ).status_code == 404
        assert (
            await client.delete(f"/api/v1/conversations/{conv_id}", headers=_auth(bob["token"]))
        ).status_code == 404

        chat = await client.post(
            "/api/v1/social/chats/direct",
            headers=_auth(alice["token"]),
            json={"target_user_id": bob["id"]},
        )
        chat_id = chat.json()["id"]
        assert (
            await client.get(
                f"/api/v1/social/chats/{chat_id}/messages", headers=_auth(eve["token"])
            )
        ).status_code == 403


@pytest.mark.asyncio
async def test_response_caching_simulation_and_brain(isolated_sec_db: Path) -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        ex1 = await client.get("/api/v1/simulations/examples")
        ex2 = await client.get("/api/v1/simulations/examples")
        assert ex1.status_code == 200 and ex2.status_code == 200
        assert ex1.headers["x-cache"] == "MISS"
        assert ex2.headers["x-cache"] == "HIT"

        c1 = await client.post(
            "/api/v1/simulations/compute",
            json={"sim_type": "projectile_motion", "params": {"v0": 40.0, "angle_deg": 45.0}},
        )
        c2 = await client.post(
            "/api/v1/simulations/compute",
            json={"sim_type": "projectile_motion", "params": {"angle_deg": 45.0, "v0": 40.0}},
        )
        assert c1.headers["x-cache"] == "MISS"
        assert c2.headers["x-cache"] == "HIT"
        assert c1.json()["sim_3d"]["computed_metrics"] == c2.json()["sim_3d"]["computed_metrics"]

    orchestrator = BrainOrchestrator()
    r1 = await orchestrator.run_turn(
        conversation_id="cache-c1",
        user_id="cache-u1",
        mode="theory",
        user_text="Derive Newton second law in polar coordinates.",
        visuals_enabled=True,
    )
    r2 = await orchestrator.run_turn(
        conversation_id="cache-c2",
        user_id="cache-u1",
        mode="theory",
        user_text="Derive Newton second law in polar coordinates.",
        visuals_enabled=True,
    )
    assert r1.metadata.cached is False
    assert r2.metadata.cached is True
    assert brain_response_cache.stats()["hits"] >= 1


@pytest.mark.asyncio
async def test_spec_section12_failure_scenarios_honest_degradation(
    isolated_sec_db: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Scenario A & B: Network down & AI providers down with allow_mock_providers=False
    def offline_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("No internet connectivity", request=request)

    offline_transport = httpx.MockTransport(offline_handler)
    strict_settings = Settings(
        allow_mock_providers=False,
        gpt_oss_base_url="https://gpt-oss.invalid/v1",
        gpt_oss_api_key="test-key",
        perplexity_api_key="test-key",
        gemini_api_key="test-key",
    )
    strict_orchestrator = BrainOrchestrator(
        settings=strict_settings,
        adapters={
            "ollama": OllamaAdapter(strict_settings, transport=offline_transport),
            "gpt_oss": GptOssAdapter(strict_settings, transport=offline_transport),
            "perplexity": PerplexityAdapter(strict_settings, transport=offline_transport),
            "gemini": GeminiAdapter(strict_settings, transport=offline_transport),
            "scipy": SciPyVerifierAdapter(),
            "cpp": CppComputeAdapter(),
        },
    )
    outage_resp = await strict_orchestrator.run_turn(
        conversation_id="outage-conv",
        user_id="local-student",
        mode="quick",
        user_text="Calculate escape velocity from Earth surface.",
        visuals_enabled=False,
    )
    # Never crashes and never pretends mocked success or fabricated citations
    assert "gpt_oss:failed" in outage_resp.metadata.degraded_components
    assert outage_resp.metadata.mocked_providers == []
    assert outage_resp.visual_workspace.citations == []
    assert outage_resp.metadata.verification_status in ("partial", "scipy_verified", "cpp_verified")

    # Scenario C: Visualization engine failure must NOT destroy a successful lecture
    def broken_sim(_user_text: str):
        raise RuntimeError("Sim engine offline")

    monkeypatch.setattr("app.brain.orchestrator.build_sim_blocks_for_topic", broken_sim)
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        stream_res = await client.post(
            "/api/v1/chat/stream",
            json={
                "mode": "direct",
                "message_text": "Simulate a two-body Keplerian orbit.",
                "input_type": "text",
                "visuals_enabled": True,
                "declared_level": "University",
                "attachment_ids": [],
            },
        )
        assert stream_res.status_code == 200
        blocks = stream_res.text.strip().split("\n\n")
        final_line = [ln for ln in blocks[-1].splitlines() if ln.startswith("data: ")][0]
        final_payload = json.loads(final_line[6:])
        resp_obj = final_payload["response"]
        assert len(resp_obj["visual_workspace"]["blocks"]) >= 3
        assert any(
            "visualization:Sim engine offline" in d
            for d in resp_obj["metadata"]["degraded_components"]
        )

    # Scenario D: App reopened after interruption restores conversation & diagnostic progress
    monkeypatch.undo()
    restarted_app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=restarted_app), base_url="http://test"
    ) as client1:
        s1 = await client1.post(
            "/api/v1/chat/stream",
            json={
                "mode": "masterclass",
                "message_text": "Teach me Keplerian orbital mechanics.",
                "input_type": "text",
                "visuals_enabled": True,
                "attachment_ids": [],
            },
        )
        assert s1.status_code == 200
        final_1 = json.loads(
            [
                ln
                for ln in s1.text.strip().split("\n\n")[-1].splitlines()
                if ln.startswith("data: ")
            ][0][6:]
        )
        conv_id = final_1["conversation"]["id"]
        assert final_1["response"]["visual_workspace"]["diagnostic_state"]["question_index"] == 1

    # Brand new ASGI app & client simulating reopening after app termination
    reopened_app = create_app()
    async with AsyncClient(
        transport=ASGITransport(app=reopened_app), base_url="http://test"
    ) as client2:
        restored = await client2.get(f"/api/v1/conversations/{conv_id}")
        assert restored.status_code == 200
        assert restored.json()["mode"] == "masterclass"
        assert len(restored.json()["messages"]) == 2

        s2 = await client2.post(
            "/api/v1/chat/stream",
            json={
                "conversation_id": conv_id,
                "mode": "masterclass",
                "message_text": "Angular momentum stays constant in central force fields.",
                "input_type": "text",
                "visuals_enabled": True,
                "attachment_ids": [],
            },
        )
        assert s2.status_code == 200
        final_2 = json.loads(
            [
                ln
                for ln in s2.text.strip().split("\n\n")[-1].splitlines()
                if ln.startswith("data: ")
            ][0][6:]
        )
        assert final_2["response"]["visual_workspace"]["diagnostic_state"]["question_index"] == 2
