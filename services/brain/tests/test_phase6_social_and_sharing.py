"""Phase 6 tests: auth, profiles, follow, 200-cap groups, WebSockets, and session sharing."""

from __future__ import annotations

import json
from pathlib import Path
from uuid import uuid4

import pytest
from alembic.config import Config
from fastapi.testclient import TestClient
from httpx import ASGITransport, AsyncClient

from alembic import command
from app.core.config import get_settings
from app.db.models import Profile, User
from app.db.session import get_session_factory, reset_db_engine
from app.main import create_app


@pytest.fixture()
def isolated_social_db(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    db_file = tmp_path / "phase6_social.db"
    db_url = f"sqlite+aiosqlite:///{db_file.as_posix()}"
    monkeypatch.setenv("DATABASE_URL", db_url)
    monkeypatch.setenv("ALLOW_MOCK_PROVIDERS", "true")
    monkeypatch.setenv("JWT_SECRET", "phase6-test-secret-key-at-least-32-bytes")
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


async def _register_user(
    client: AsyncClient,
    username: str,
    display_name: str,
    academic_status: str = "BSc Aerospace Engineering",
) -> dict[str, str]:
    resp = await client.post(
        "/api/v1/auth/register",
        json={
            "username": username,
            "email": f"{username}@apollon.test",
            "password": "StrongPassword!123",
            "display_name": display_name,
            "academic_status": academic_status,
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return {"token": data["access_token"], "id": data["user"]["id"], "username": username}


def _auth_header(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_auth_and_zero_fake_users_seeded(isolated_social_db: Path) -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        unauth = await client.get("/api/v1/social/chats")
        assert unauth.status_code == 401

        alice = await _register_user(client, "alice_astro", "Alice Vance")
        bob = await _register_user(client, "bob_qm", "Bob Dirac")

        dup = await client.post(
            "/api/v1/auth/register",
            json={
                "username": "alice_astro",
                "email": "other@apollon.test",
                "password": "StrongPassword!123",
                "display_name": "Duplicate",
            },
        )
        assert dup.status_code == 409

        bad_login = await client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "alice_astro", "password": "wrong-password"},
        )
        assert bad_login.status_code == 401

        good_login = await client.post(
            "/api/v1/auth/login",
            json={"username_or_email": "alice_astro", "password": "StrongPassword!123"},
        )
        assert good_login.status_code == 200
        assert good_login.json()["user"]["id"] == alice["id"]

        me = await client.get("/api/v1/auth/me", headers=_auth_header(alice["token"]))
        assert me.status_code == 200
        assert me.json()["username"] == "alice_astro"

        # Empty initial social state and zero fake seeded accounts
        chats = await client.get("/api/v1/social/chats", headers=_auth_header(alice["token"]))
        assert chats.status_code == 200
        assert chats.json() == []

        notifs = await client.get(
            "/api/v1/share/notifications", headers=_auth_header(alice["token"])
        )
        assert notifs.status_code == 200
        assert notifs.json() == []

        empty_search = await client.get(
            "/api/v1/social/users/search?q=nonexistent_fake_user",
            headers=_auth_header(alice["token"]),
        )
        assert empty_search.status_code == 200
        assert empty_search.json() == []

        by_username = await client.get(
            "/api/v1/social/users/search?q=bob_qm",
            headers=_auth_header(alice["token"]),
        )
        assert by_username.status_code == 200
        assert [u["user_id"] for u in by_username.json()] == [bob["id"]]

        by_id = await client.get(
            f"/api/v1/social/users/search?q={bob['id']}",
            headers=_auth_header(alice["token"]),
        )
        assert by_id.status_code == 200
        assert [u["username"] for u in by_id.json()] == ["bob_qm"]


@pytest.mark.asyncio
async def test_profile_fields_follow_unfollow_and_privacy(isolated_social_db: Path) -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        alice = await _register_user(client, "alice_prof", "Alice")
        bob = await _register_user(client, "bob_prof", "Bob")

        patch = await client.patch(
            "/api/v1/social/profiles/me",
            headers=_auth_header(alice["token"]),
            json={
                "display_name": "Alice Orbit",
                "bio": "Astrodynamics & GNC",
                "description": "Studying low-thrust spiral transfers and state estimation.",
                "academic_status": "MSc Astronautics",
                "educational_interests": ["Orbital Mechanics", "Optimal Control"],
                "research_interests": ["Cislunar Navigation", "Solar Sails"],
                "privacy_settings": {
                    "discoverable": True,
                    "allow_messages_from": "followers",
                    "allow_session_shares": True,
                },
            },
        )
        assert patch.status_code == 200, patch.text
        prof = patch.json()
        assert prof["display_name"] == "Alice Orbit"
        assert prof["academic_status"] == "MSc Astronautics"
        assert prof["educational_interests"] == ["Orbital Mechanics", "Optimal Control"]
        assert prof["research_interests"] == ["Cislunar Navigation", "Solar Sails"]
        assert prof["privacy_settings"]["allow_messages_from"] == "followers"

        by_id = await client.get(
            f"/api/v1/social/profiles/{alice['id']}", headers=_auth_header(bob["token"])
        )
        assert by_id.status_code == 200
        assert by_id.json()["username"] == "alice_prof"
        assert by_id.json()["followers_count"] == 0

        # Privacy check: followers-only messaging blocks Bob before following
        blocked = await client.post(
            "/api/v1/social/chats/direct",
            headers=_auth_header(bob["token"]),
            json={"target_user_id": alice["id"]},
        )
        assert blocked.status_code == 403

        # Follow updates both follower/following counts
        followed = await client.post(
            f"/api/v1/social/follow/{alice['id']}",
            headers=_auth_header(bob["token"]),
        )
        assert followed.status_code == 200
        assert followed.json()["followers_count"] == 1
        assert followed.json()["is_following"] is True

        bob_prof = await client.get(
            f"/api/v1/social/profiles/{bob['username']}", headers=_auth_header(bob["token"])
        )
        assert bob_prof.status_code == 200
        assert bob_prof.json()["following_count"] == 1

        # Now direct chat succeeds
        opened = await client.post(
            "/api/v1/social/chats/direct",
            headers=_auth_header(bob["token"]),
            json={"target_user_id": alice["id"]},
        )
        assert opened.status_code == 200
        assert opened.json()["type"] == "direct"

        # Unfollow resets counts cleanly
        unfollowed = await client.delete(
            f"/api/v1/social/follow/{alice['id']}",
            headers=_auth_header(bob["token"]),
        )
        assert unfollowed.status_code == 200
        assert unfollowed.json()["followers_count"] == 0
        assert unfollowed.json()["is_following"] is False


@pytest.mark.asyncio
async def test_group_200_member_cap_and_201st_member_rejected(isolated_social_db: Path) -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        owner = await _register_user(client, "grp_owner", "Group Owner")
        member_200 = await _register_user(client, "member_200", "Member 200")
        member_201 = await _register_user(client, "member_201", "Member 201")

        # Seed 198 additional real User + Profile rows efficiently so owner + 198 = 199 members
        seed_ids: list[str] = []
        factory = get_session_factory()
        async with factory() as session:
            for idx in range(1, 199):
                uid = str(uuid4())
                seed_ids.append(uid)
                session.add(
                    User(
                        id=uid,
                        username=f"cohort_{idx:03d}",
                        email=f"cohort_{idx:03d}@apollon.test",
                        password_hash="seeded-hash",
                        is_active=True,
                    )
                )
                session.add(
                    Profile(
                        user_id=uid,
                        display_name=f"Cohort {idx:03d}",
                        bio="",
                        description="",
                        academic_status="Undergraduate",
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

        # Creating a group already above 200 members (owner + 198 + 2 = 201) fails immediately
        over_create = await client.post(
            "/api/v1/social/groups",
            headers=_auth_header(owner["token"]),
            json={
                "name": "Oversized Cohort",
                "description": "Should fail at creation",
                "member_ids": [*seed_ids, member_200["id"], member_201["id"]],
                "max_members": 200,
            },
        )
        assert over_create.status_code == 409

        # Create group with 199 members (owner + 198)
        created = await client.post(
            "/api/v1/social/groups",
            headers=_auth_header(owner["token"]),
            json={
                "name": "Astrodynamics Cohort",
                "description": "200-member study seminar",
                "member_ids": seed_ids,
                "max_members": 200,
            },
        )
        assert created.status_code == 201, created.text
        group_summary = created.json()
        assert group_summary["member_count"] == 199
        group_id = group_summary["group_id"]

        # Adding the 200th member succeeds
        join_200 = await client.post(
            f"/api/v1/social/groups/{group_id}/members",
            headers=_auth_header(owner["token"]),
            json={"user_id": member_200["id"]},
        )
        assert join_200.status_code == 201, join_200.text
        assert join_200.json()["member_count"] == 200

        # Adding the 201st member MUST be rejected by backend enforcement
        join_201 = await client.post(
            f"/api/v1/social/groups/{group_id}/members",
            headers=_auth_header(owner["token"]),
            json={"user_id": member_201["id"]},
        )
        assert join_201.status_code == 409
        assert "200-member limit" in join_201.json()["detail"]


def test_websocket_realtime_messaging_persistence_and_delivery_status(
    isolated_social_db: Path,
) -> None:
    app = create_app()
    with TestClient(app) as client:
        r_a = client.post(
            "/api/v1/auth/register",
            json={
                "username": "ws_alice",
                "email": "ws_alice@apollon.test",
                "password": "StrongPassword!123",
                "display_name": "WS Alice",
            },
        )
        r_b = client.post(
            "/api/v1/auth/register",
            json={
                "username": "ws_bob",
                "email": "ws_bob@apollon.test",
                "password": "StrongPassword!123",
                "display_name": "WS Bob",
            },
        )
        assert r_a.status_code == 201 and r_b.status_code == 201
        alice_tok = r_a.json()["access_token"]
        bob_tok = r_b.json()["access_token"]
        bob_id = r_b.json()["user"]["id"]

        chat_resp = client.post(
            "/api/v1/social/chats/direct",
            headers=_auth_header(alice_tok),
            json={"target_user_id": bob_id},
        )
        assert chat_resp.status_code == 200
        chat_id = chat_resp.json()["id"]

        # Message while Bob is offline starts as "sent"
        offline_msg = client.post(
            f"/api/v1/social/chats/{chat_id}/messages",
            headers=_auth_header(alice_tok),
            json={"body": "Offline orbital note"},
        )
        assert offline_msg.status_code == 201
        assert offline_msg.json()["delivery_status"] == "sent"

        # Connect both over WebSockets
        with (
            client.websocket_connect(f"/ws/social?token={alice_tok}") as ws_a,
            client.websocket_connect(f"/ws/social?token={bob_tok}") as ws_b,
        ):
            ws_a.send_text(
                json.dumps(
                    {
                        "type": "send_message",
                        "chat_id": chat_id,
                        "body": "Live WebSocket derivation check",
                    }
                )
            )
            ev_bob = ws_b.receive_json()
            ev_alice = ws_a.receive_json()
            assert ev_bob["type"] == "chat_message"
            assert ev_alice["type"] == "chat_message"
            assert ev_bob["message"]["body"] == "Live WebSocket derivation check"
            assert ev_bob["message"]["delivery_status"] == "delivered"

            ws_b.send_text(json.dumps({"type": "mark_read", "chat_id": chat_id}))
            read_ev_a = ws_a.receive_json()
            read_ev_b = ws_b.receive_json()
            assert read_ev_a["type"] == "messages_read"
            assert read_ev_a["reader_id"] == bob_id
            assert read_ev_b["type"] == "messages_read"

        history = client.get(
            f"/api/v1/social/chats/{chat_id}/messages",
            headers=_auth_header(alice_tok),
        )
        assert history.status_code == 200
        msgs = history.json()
        assert len(msgs) == 2
        assert all(m["delivery_status"] == "read" for m in msgs)


@pytest.mark.asyncio
async def test_complete_session_sharing_confirmation_notification_and_readonly_access(
    isolated_social_db: Path,
) -> None:
    app = create_app()
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        alice = await _register_user(client, "share_alice", "Share Alice")
        bob = await _register_user(client, "share_bob", "Share Bob")
        eve = await _register_user(client, "share_eve", "Outsider Eve")

        # Run a learning turn in direct mode so equations, 2D diagram, and 3D sim are stored
        stream_resp = await client.post(
            "/api/v1/chat/stream",
            headers=_auth_header(alice["token"]),
            json={
                "mode": "direct",
                "message_text": "Simulate a two-body Keplerian orbit and orbital transfer.",
                "input_type": "text",
                "visuals_enabled": True,
                "declared_level": "University",
                "attachment_ids": [],
            },
        )
        assert stream_resp.status_code == 200, stream_resp.text

        conv_id: str | None = None
        for line in stream_resp.text.splitlines():
            if line.startswith("data:") and '"conversation_id"' in line:
                payload = json.loads(line[5:].strip())
                conv_id = payload.get("conversation_id")
                if conv_id:
                    break
        assert conv_id is not None

        direct = await client.post(
            "/api/v1/social/chats/direct",
            headers=_auth_header(alice["token"]),
            json={"target_user_id": bob["id"]},
        )
        assert direct.status_code == 200
        chat_id = direct.json()["id"]

        # Sharing without explicit confirmation must fail
        unconfirmed = await client.post(
            "/api/v1/share/sessions",
            headers=_auth_header(alice["token"]),
            json={
                "conversation_id": conv_id,
                "target_chat_id": chat_id,
                "confirmed": False,
            },
        )
        assert unconfirmed.status_code == 400

        # Sharing with confirmed=True creates snapshot, chat message, and notification
        shared = await client.post(
            "/api/v1/share/sessions",
            headers=_auth_header(alice["token"]),
            json={
                "conversation_id": conv_id,
                "target_chat_id": chat_id,
                "confirmed": True,
            },
        )
        assert shared.status_code == 201, shared.text
        shared_data = shared.json()
        assert shared_data["read_only"] is True
        shared_id = shared_data["id"]

        snapshot_msgs = shared_data["snapshot"]["messages"]
        assert len(snapshot_msgs) >= 2
        assistant_msgs = [m for m in snapshot_msgs if m["role"] == "assistant"]
        dual = assistant_msgs[0]["dual_channel"]
        assert dual is not None
        block_types = {b["type"] for b in dual["visual_workspace"]["blocks"]}
        assert "diagram_2d" in block_types
        assert "simulation_3d" in block_types

        # Recipient sees shared_session message in chat thread
        chat_msgs = await client.get(
            f"/api/v1/social/chats/{chat_id}/messages",
            headers=_auth_header(bob["token"]),
        )
        assert chat_msgs.status_code == 200
        assert any(
            m["message_type"] == "shared_session" and m["shared_session_id"] == shared_id
            for m in chat_msgs.json()
        )

        # Recipient notification appears unopened first
        notifs_before = await client.get(
            "/api/v1/share/notifications", headers=_auth_header(bob["token"])
        )
        assert notifs_before.status_code == 200
        assert len(notifs_before.json()) == 1
        assert notifs_before.json()[0]["shared_session_id"] == shared_id
        assert notifs_before.json()[0]["opened_at"] is None

        # Recipient opens read-only shared session snapshot
        bob_view = await client.get(
            f"/api/v1/share/sessions/{shared_id}", headers=_auth_header(bob["token"])
        )
        assert bob_view.status_code == 200
        assert bob_view.json()["read_only"] is True
        assert bob_view.json()["snapshot"]["conversation"]["id"] == conv_id

        notifs_after = await client.get(
            "/api/v1/share/notifications", headers=_auth_header(bob["token"])
        )
        assert notifs_after.json()[0]["opened_at"] is not None

        # Outsider is blocked by backend access control
        eve_view = await client.get(
            f"/api/v1/share/sessions/{shared_id}", headers=_auth_header(eve["token"])
        )
        assert eve_view.status_code == 403
