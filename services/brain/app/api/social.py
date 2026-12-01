"""Social profiles, follow graph, user search, 200-cap groups, and real-time WebSocket chat."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from apollon_schemas import (
    ChatRoomSummary,
    DirectChatRequest,
    GroupAddMemberRequest,
    GroupCreateRequest,
    ProfileUpdateRequest,
    SendChatMessageRequest,
    SocialChatMessage,
    SocialPrivacySettings,
    SocialProfileView,
)
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    WebSocket,
    WebSocketDisconnect,
    status,
)
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token, get_authenticated_user
from app.db.models import Chat, ChatMessage, Follow, Group, GroupMember, Profile, User
from app.db.session import get_db_session, get_session_factory
from app.social.ws_hub import ws_hub

router = APIRouter(tags=["social"])
DbSessionDep = Annotated[AsyncSession, Depends(get_db_session)]
CurrentUserDep = Annotated[User, Depends(get_authenticated_user)]

HARD_GROUP_CAP = 200


def _build_profile_view(user: User, profile: Profile, is_following: bool) -> SocialProfileView:
    privacy = SocialPrivacySettings.model_validate(profile.privacy_settings or {})
    avatar_url = f"/api/v1/assets/{profile.avatar_asset_id}" if profile.avatar_asset_id else None
    return SocialProfileView(
        user_id=user.id,
        username=user.username,
        display_name=profile.display_name,
        avatar_url=avatar_url,
        bio=profile.bio,
        description=profile.description,
        academic_status=profile.academic_status,
        educational_interests=list(profile.educational_interests or []),
        research_interests=list(profile.research_interests or []),
        followers_count=profile.followers_count,
        following_count=profile.following_count,
        is_following=is_following,
        privacy_settings=privacy,
    )


async def _chat_participant_ids(session: AsyncSession, chat: Chat) -> list[str]:
    if chat.type == "direct" and chat.direct_pair_key:
        return chat.direct_pair_key.split(":", 1)
    if chat.type == "group" and chat.group_id:
        rows = (
            await session.scalars(
                select(GroupMember.user_id).where(GroupMember.group_id == chat.group_id)
            )
        ).all()
        return list(rows)
    return []


async def _ensure_chat_member(
    session: AsyncSession, chat_id: str, user_id: str
) -> tuple[Chat, list[str]]:
    chat = await session.scalar(select(Chat).where(Chat.id == chat_id))
    if chat is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Chat not found.")
    members = await _chat_participant_ids(session, chat)
    if user_id not in members:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this conversation.",
        )
    return chat, members


@router.get("/api/v1/social/users/search", response_model=list[SocialProfileView])
async def search_users(
    current_user: CurrentUserDep,
    session: DbSessionDep,
    q: str = Query(default="", max_length=100),
) -> list[SocialProfileView]:
    """Search registered users by unique username or exact user ID (never returns fake users)."""
    term = q.strip()
    if not term:
        return []

    like_expr = f"%{term}%"
    stmt = (
        select(User, Profile)
        .join(Profile, Profile.user_id == User.id)
        .where(
            User.id != "local-student",
            User.is_active.is_(True),
            or_(User.username.ilike(like_expr), User.id == term),
        )
        .limit(25)
    )
    rows = (await session.execute(stmt)).all()
    if not rows:
        return []

    following_ids = set(
        (
            await session.scalars(
                select(Follow.following_id).where(Follow.follower_id == current_user.id)
            )
        ).all()
    )
    results: list[SocialProfileView] = []
    for u, p in rows:
        privacy = SocialPrivacySettings.model_validate(p.privacy_settings or {})
        if not privacy.discoverable and u.id != current_user.id and u.id != term:
            continue
        results.append(_build_profile_view(u, p, u.id in following_ids))
    return results


@router.get("/api/v1/social/profiles/{username_or_id}", response_model=SocialProfileView)
async def get_social_profile(
    username_or_id: str,
    current_user: CurrentUserDep,
    session: DbSessionDep,
) -> SocialProfileView:
    row = (
        await session.execute(
            select(User, Profile)
            .join(Profile, Profile.user_id == User.id)
            .where(
                User.id != "local-student",
                or_(User.username == username_or_id, User.id == username_or_id),
            )
        )
    ).first()
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")
    user, profile = row
    is_following = (
        await session.scalar(
            select(Follow).where(
                Follow.follower_id == current_user.id,
                Follow.following_id == user.id,
            )
        )
        is not None
    )
    return _build_profile_view(user, profile, is_following)


@router.patch("/api/v1/social/profiles/me", response_model=SocialProfileView)
async def update_my_profile(
    payload: ProfileUpdateRequest,
    current_user: CurrentUserDep,
    session: DbSessionDep,
) -> SocialProfileView:
    profile = await session.scalar(select(Profile).where(Profile.user_id == current_user.id))
    if profile is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Profile not found.")

    if payload.display_name is not None:
        profile.display_name = payload.display_name.strip()
    if payload.avatar_url is not None:
        profile.avatar_asset_id = payload.avatar_url.strip() or None
    if payload.bio is not None:
        profile.bio = payload.bio.strip()
    if payload.description is not None:
        profile.description = payload.description.strip()
    if payload.academic_status is not None:
        profile.academic_status = payload.academic_status.strip()
    if payload.educational_interests is not None:
        profile.educational_interests = [
            s.strip() for s in payload.educational_interests if s.strip()
        ]
    if payload.research_interests is not None:
        profile.research_interests = [s.strip() for s in payload.research_interests if s.strip()]
    if payload.privacy_settings is not None:
        profile.privacy_settings = payload.privacy_settings.model_dump()

    await session.commit()
    await session.refresh(profile)
    return _build_profile_view(current_user, profile, False)


@router.post("/api/v1/social/follow/{target_user_id}", response_model=SocialProfileView)
async def follow_user(
    target_user_id: str,
    current_user: CurrentUserDep,
    session: DbSessionDep,
) -> SocialProfileView:
    if target_user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="You cannot follow yourself."
        )

    target = await session.scalar(
        select(User).where(User.id == target_user_id, User.id != "local-student")
    )
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    target_profile = await session.scalar(select(Profile).where(Profile.user_id == target.id))
    my_profile = await session.scalar(select(Profile).where(Profile.user_id == current_user.id))
    assert target_profile is not None and my_profile is not None

    existing = await session.scalar(
        select(Follow).where(
            Follow.follower_id == current_user.id, Follow.following_id == target.id
        )
    )
    if existing is None:
        session.add(Follow(follower_id=current_user.id, following_id=target.id))
        target_profile.followers_count += 1
        my_profile.following_count += 1
        await session.commit()
        await session.refresh(target_profile)

    return _build_profile_view(target, target_profile, True)


@router.delete("/api/v1/social/follow/{target_user_id}", response_model=SocialProfileView)
async def unfollow_user(
    target_user_id: str,
    current_user: CurrentUserDep,
    session: DbSessionDep,
) -> SocialProfileView:
    target = await session.scalar(
        select(User).where(User.id == target_user_id, User.id != "local-student")
    )
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    target_profile = await session.scalar(select(Profile).where(Profile.user_id == target.id))
    my_profile = await session.scalar(select(Profile).where(Profile.user_id == current_user.id))
    assert target_profile is not None and my_profile is not None

    existing = await session.scalar(
        select(Follow).where(
            Follow.follower_id == current_user.id, Follow.following_id == target.id
        )
    )
    if existing is not None:
        await session.delete(existing)
        target_profile.followers_count = max(0, target_profile.followers_count - 1)
        my_profile.following_count = max(0, my_profile.following_count - 1)
        await session.commit()
        await session.refresh(target_profile)

    return _build_profile_view(target, target_profile, False)


@router.get("/api/v1/social/chats", response_model=list[ChatRoomSummary])
async def list_my_chats(
    current_user: CurrentUserDep,
    session: DbSessionDep,
) -> list[ChatRoomSummary]:
    """List only 1:1 and group chats belonging to the current user (empty initially)."""
    direct_chats = (
        await session.scalars(
            select(Chat).where(
                Chat.type == "direct",
                or_(
                    Chat.direct_pair_key.like(f"{current_user.id}:%"),
                    Chat.direct_pair_key.like(f"%:{current_user.id}"),
                ),
            )
        )
    ).all()

    group_chats = (
        await session.scalars(
            select(Chat)
            .join(GroupMember, GroupMember.group_id == Chat.group_id)
            .where(Chat.type == "group", GroupMember.user_id == current_user.id)
        )
    ).all()

    summaries: list[ChatRoomSummary] = []
    for chat in [*direct_chats, *group_chats]:
        last_msg = await session.scalar(
            select(ChatMessage)
            .where(ChatMessage.chat_id == chat.id)
            .order_by(ChatMessage.created_at.desc())
            .limit(1)
        )
        if chat.type == "direct" and chat.direct_pair_key:
            u1, u2 = chat.direct_pair_key.split(":", 1)
            peer_id = u2 if u1 == current_user.id else u1
            peer = await session.scalar(select(User).where(User.id == peer_id))
            title = f"@{peer.username}" if peer else "Direct Chat"
            summaries.append(
                ChatRoomSummary(
                    id=chat.id,
                    type="direct",
                    title=title,
                    group_id=None,
                    member_count=2,
                    max_members=2,
                    last_message_preview=last_msg.body[:80] if last_msg else None,
                    last_message_at=chat.last_message_at.isoformat()
                    if chat.last_message_at
                    else None,
                )
            )
        elif chat.group_id:
            grp = await session.scalar(select(Group).where(Group.id == chat.group_id))
            count = (
                await session.scalar(
                    select(func.count(GroupMember.user_id)).where(
                        GroupMember.group_id == chat.group_id
                    )
                )
                or 0
            )
            summaries.append(
                ChatRoomSummary(
                    id=chat.id,
                    type="group",
                    title=grp.name if grp else "Study Group",
                    group_id=chat.group_id,
                    member_count=int(count),
                    max_members=grp.max_members if grp else HARD_GROUP_CAP,
                    last_message_preview=last_msg.body[:80] if last_msg else None,
                    last_message_at=chat.last_message_at.isoformat()
                    if chat.last_message_at
                    else None,
                )
            )

    summaries.sort(key=lambda c: c.last_message_at or "", reverse=True)
    return summaries


@router.post("/api/v1/social/chats/direct", response_model=ChatRoomSummary)
async def open_or_create_direct_chat(
    payload: DirectChatRequest,
    current_user: CurrentUserDep,
    session: DbSessionDep,
) -> ChatRoomSummary:
    if payload.target_user_id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Cannot open a DM with yourself."
        )

    peer = await session.scalar(
        select(User).where(User.id == payload.target_user_id, User.id != "local-student")
    )
    if peer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Target user not found.")

    peer_profile = await session.scalar(select(Profile).where(Profile.user_id == peer.id))
    privacy = SocialPrivacySettings.model_validate(
        (peer_profile.privacy_settings if peer_profile else {}) or {}
    )
    if privacy.allow_messages_from == "followers":
        follows = await session.scalar(
            select(Follow).where(
                Follow.follower_id == current_user.id, Follow.following_id == peer.id
            )
        )
        if follows is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="This user only accepts direct messages from followers.",
            )

    pair_key = ":".join(sorted([current_user.id, peer.id]))
    chat = await session.scalar(select(Chat).where(Chat.direct_pair_key == pair_key))
    if chat is None:
        chat = Chat(id=str(uuid4()), type="direct", direct_pair_key=pair_key)
        session.add(chat)
        await session.commit()
        await session.refresh(chat)

    return ChatRoomSummary(
        id=chat.id,
        type="direct",
        title=f"@{peer.username}",
        group_id=None,
        member_count=2,
        max_members=2,
        last_message_preview=None,
        last_message_at=chat.last_message_at.isoformat() if chat.last_message_at else None,
    )


@router.post(
    "/api/v1/social/groups", response_model=ChatRoomSummary, status_code=status.HTTP_201_CREATED
)
async def create_group(
    payload: GroupCreateRequest,
    current_user: CurrentUserDep,
    session: DbSessionDep,
) -> ChatRoomSummary:
    """Create an academic discussion group with a backend-enforced 200-member limit."""
    effective_cap = min(payload.max_members, HARD_GROUP_CAP)
    unique_members = list(dict.fromkeys([current_user.id, *payload.member_ids]))
    if len(unique_members) > effective_cap:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Group membership cannot exceed {effective_cap} members.",
        )

    valid_users = set(
        (
            await session.scalars(
                select(User.id).where(User.id.in_(unique_members), User.id != "local-student")
            )
        ).all()
    )
    if len(valid_users) != len(unique_members):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="One or more invited users do not exist.",
        )

    group = Group(
        id=str(uuid4()),
        name=payload.name.strip(),
        description=payload.description.strip(),
        creator_id=current_user.id,
        max_members=effective_cap,
    )
    chat = Chat(id=str(uuid4()), type="group", group_id=group.id)
    session.add(group)
    session.add(chat)
    await session.flush()

    for uid in unique_members:
        session.add(
            GroupMember(
                group_id=group.id,
                user_id=uid,
                role="owner" if uid == current_user.id else "member",
            )
        )
    await session.commit()

    return ChatRoomSummary(
        id=chat.id,
        type="group",
        title=group.name,
        group_id=group.id,
        member_count=len(unique_members),
        max_members=effective_cap,
        last_message_preview=None,
        last_message_at=None,
    )


@router.post("/api/v1/social/groups/{group_id}/members", status_code=status.HTTP_201_CREATED)
async def add_group_member(
    group_id: str,
    payload: GroupAddMemberRequest,
    current_user: CurrentUserDep,
    session: DbSessionDep,
) -> dict[str, int | str]:
    """Add a member to a group, strictly enforcing the 200-member backend cap."""
    group = await session.scalar(select(Group).where(Group.id == group_id))
    if group is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Group not found.")

    requester_membership = await session.scalar(
        select(GroupMember).where(
            and_(GroupMember.group_id == group_id, GroupMember.user_id == current_user.id)
        )
    )
    if requester_membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only existing group members can invite others.",
        )

    target_user = await session.scalar(
        select(User).where(User.id == payload.user_id, User.id != "local-student")
    )
    if target_user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Invited user not found.")

    already = await session.scalar(
        select(GroupMember).where(
            and_(GroupMember.group_id == group_id, GroupMember.user_id == payload.user_id)
        )
    )
    if already is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="User already in group.")

    # Backend-enforced 200-member limit check
    current_count = int(
        await session.scalar(
            select(func.count(GroupMember.user_id)).where(GroupMember.group_id == group_id)
        )
        or 0
    )
    cap = min(group.max_members, HARD_GROUP_CAP)
    if current_count >= cap:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Group has reached the {cap}-member limit.",
        )

    session.add(GroupMember(group_id=group_id, user_id=payload.user_id, role="member"))
    await session.commit()
    return {"group_id": group_id, "user_id": payload.user_id, "member_count": current_count + 1}


@router.get("/api/v1/social/chats/{chat_id}/messages", response_model=list[SocialChatMessage])
async def get_chat_messages(
    chat_id: str,
    current_user: CurrentUserDep,
    session: DbSessionDep,
) -> list[SocialChatMessage]:
    _, _ = await _ensure_chat_member(session, chat_id, current_user.id)
    rows = (
        await session.execute(
            select(ChatMessage, User.username)
            .join(User, User.id == ChatMessage.sender_id)
            .where(ChatMessage.chat_id == chat_id)
            .order_by(ChatMessage.created_at.asc())
        )
    ).all()

    dirty = False
    for msg, _ in rows:
        if msg.sender_id != current_user.id and msg.delivery_status == "sent":
            msg.delivery_status = "delivered"
            dirty = True
    if dirty:
        await session.commit()

    return [
        SocialChatMessage(
            id=msg.id,
            chat_id=msg.chat_id,
            sender_id=msg.sender_id,
            sender_username=uname,
            message_type=msg.message_type,  # type: ignore[arg-type]
            body=msg.body,
            attachment_asset_id=msg.attachment_asset_id,
            shared_session_id=msg.shared_session_id,
            delivery_status=msg.delivery_status,  # type: ignore[arg-type]
            created_at=msg.created_at.isoformat(),
        )
        for msg, uname in rows
    ]


async def _persist_and_broadcast_message(
    *,
    session: AsyncSession,
    chat: Chat,
    members: list[str],
    sender: User,
    body: str,
    message_type: str = "text",
    attachment_asset_id: str | None = None,
    shared_session_id: str | None = None,
) -> SocialChatMessage:
    recipients = [uid for uid in members if uid != sender.id]
    any_online = any(ws_hub.is_online(uid) for uid in recipients)
    initial_status = "delivered" if any_online else "sent"

    msg = ChatMessage(
        id=str(uuid4()),
        chat_id=chat.id,
        sender_id=sender.id,
        message_type=message_type,
        body=body.strip(),
        attachment_asset_id=attachment_asset_id,
        shared_session_id=shared_session_id,
        delivery_status=initial_status,
    )
    chat.last_message_at = datetime.now(UTC)
    session.add(msg)
    await session.commit()
    await session.refresh(msg)

    dto = SocialChatMessage(
        id=msg.id,
        chat_id=msg.chat_id,
        sender_id=msg.sender_id,
        sender_username=sender.username,
        message_type=msg.message_type,  # type: ignore[arg-type]
        body=msg.body,
        attachment_asset_id=msg.attachment_asset_id,
        shared_session_id=msg.shared_session_id,
        delivery_status=msg.delivery_status,  # type: ignore[arg-type]
        created_at=msg.created_at.isoformat(),
    )
    await ws_hub.send_to_users(members, {"type": "chat_message", "message": dto.model_dump()})
    return dto


@router.post(
    "/api/v1/social/chats/{chat_id}/messages",
    response_model=SocialChatMessage,
    status_code=status.HTTP_201_CREATED,
)
async def send_chat_message(
    chat_id: str,
    payload: SendChatMessageRequest,
    current_user: CurrentUserDep,
    session: DbSessionDep,
) -> SocialChatMessage:
    chat, members = await _ensure_chat_member(session, chat_id, current_user.id)
    msg_type = "attachment" if payload.attachment_asset_id else "text"
    return await _persist_and_broadcast_message(
        session=session,
        chat=chat,
        members=members,
        sender=current_user,
        body=payload.body,
        message_type=msg_type,
        attachment_asset_id=payload.attachment_asset_id,
    )


@router.websocket("/ws/social")
async def social_websocket(
    websocket: WebSocket,
    token: str = Query(default=""),
) -> None:
    """Real-time WebSocket channel for messaging, delivery status, and share alerts."""
    if not token:
        await websocket.close(code=4401)
        return
    try:
        claims = decode_access_token(token)
        user_id = str(claims.get("sub", ""))
        if not user_id:
            await websocket.close(code=4401)
            return
    except HTTPException:
        await websocket.close(code=4401)
        return

    factory = get_session_factory()
    async with factory() as session:
        user = await session.scalar(
            select(User).where(User.id == user_id, User.is_active.is_(True))
        )
        if user is None:
            await websocket.close(code=4401)
            return

    await ws_hub.connect(user_id, websocket)
    try:
        while True:
            raw = await websocket.receive_text()
            data = json.loads(raw)
            msg_type = data.get("type")
            async with factory() as session:
                sender = await session.scalar(select(User).where(User.id == user_id))
                if sender is None:
                    break
                if msg_type == "send_message":
                    chat_id = str(data.get("chat_id", ""))
                    body = str(data.get("body", "")).strip()
                    if not chat_id or not body:
                        continue
                    chat, members = await _ensure_chat_member(session, chat_id, user_id)
                    await _persist_and_broadcast_message(
                        session=session,
                        chat=chat,
                        members=members,
                        sender=sender,
                        body=body,
                    )
                elif msg_type == "mark_read":
                    chat_id = str(data.get("chat_id", ""))
                    if chat_id:
                        _, members = await _ensure_chat_member(session, chat_id, user_id)
                        unread = (
                            await session.scalars(
                                select(ChatMessage).where(
                                    ChatMessage.chat_id == chat_id,
                                    ChatMessage.sender_id != user_id,
                                    ChatMessage.delivery_status != "read",
                                )
                            )
                        ).all()
                        for m in unread:
                            m.delivery_status = "read"
                        if unread:
                            await session.commit()
                            await ws_hub.send_to_users(
                                members,
                                {"type": "messages_read", "chat_id": chat_id, "reader_id": user_id},
                            )
    except WebSocketDisconnect:
        ws_hub.disconnect(user_id, websocket)
    except Exception:
        ws_hub.disconnect(user_id, websocket)
