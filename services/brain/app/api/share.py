"""Complete learning-session sharing with confirmation, notifications, and access control."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from apollon_schemas import (
    SharedSessionNotification,
    SharedSessionView,
    ShareSessionRequest,
)
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.social import _ensure_chat_member, _persist_and_broadcast_message
from app.core.security import get_authenticated_user
from app.db.models import (
    Conversation,
    DiagnosticSession,
    Message,
    SharedSession,
    SharedSessionAccess,
    User,
)
from app.db.session import get_db_session
from app.social.ws_hub import ws_hub

router = APIRouter(prefix="/api/v1/share", tags=["sharing"])
DbSessionDep = Annotated[AsyncSession, Depends(get_db_session)]
CurrentUserDep = Annotated[User, Depends(get_authenticated_user)]


@router.post("/sessions", response_model=SharedSessionView, status_code=status.HTTP_201_CREATED)
async def share_learning_session(
    payload: ShareSessionRequest,
    current_user: CurrentUserDep,
    session: DbSessionDep,
) -> SharedSessionView:
    """Confirm and share a complete AI learning session into a social chat."""
    if not payload.confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit confirmation is required before sharing a learning session.",
        )

    conv = await session.scalar(
        select(Conversation).where(Conversation.id == payload.conversation_id)
    )
    if conv is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Learning conversation not found."
        )
    if conv.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only share your own learning sessions.",
        )

    chat, members = await _ensure_chat_member(session, payload.target_chat_id, current_user.id)

    msgs = (
        await session.scalars(
            select(Message)
            .where(Message.conversation_id == conv.id)
            .order_by(Message.created_at.asc())
        )
    ).all()
    diag = await session.scalar(
        select(DiagnosticSession).where(DiagnosticSession.conversation_id == conv.id)
    )

    snapshot = {
        "conversation": {
            "id": conv.id,
            "title": conv.title,
            "mode": conv.mode,
            "subject": conv.subject,
            "visuals_enabled": conv.visuals_enabled,
            "declared_level": conv.declared_level,
        },
        "diagnostic": (
            {
                "status": diag.status,
                "determined_level": diag.determined_level,
                "identified_gaps": diag.identified_gaps_json,
                "qa_history": diag.qa_history_json,
            }
            if diag is not None
            else None
        ),
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "raw_text": m.raw_text,
                "input_type": m.input_type,
                "dual_channel": m.dual_channel_json,
                "attachments": m.attachments_json,
                "created_at": m.created_at.isoformat(),
            }
            for m in msgs
        ],
    }

    shared = SharedSession(
        id=str(uuid4()),
        source_conversation_id=conv.id,
        owner_user_id=current_user.id,
        target_chat_id=chat.id,
        snapshot_json=snapshot,
    )
    session.add(shared)
    await session.flush()

    recipients = [uid for uid in members if uid != current_user.id]
    for uid in members:
        session.add(SharedSessionAccess(shared_session_id=shared.id, user_id=uid))

    await _persist_and_broadcast_message(
        session=session,
        chat=chat,
        members=members,
        sender=current_user,
        body=f"Shared learning session: {conv.title}",
        message_type="shared_session",
        shared_session_id=shared.id,
    )

    await ws_hub.send_to_users(
        recipients,
        {
            "type": "shared_session_notification",
            "shared_session_id": shared.id,
            "title": conv.title,
            "owner_username": current_user.username,
            "target_chat_id": chat.id,
        },
    )

    return SharedSessionView(
        id=shared.id,
        source_conversation_id=shared.source_conversation_id,
        owner_username=current_user.username,
        read_only=True,
        created_at=shared.created_at.isoformat(),
        snapshot=shared.snapshot_json,
    )


@router.get("/notifications", response_model=list[SharedSessionNotification])
async def list_shared_notifications(
    current_user: CurrentUserDep,
    session: DbSessionDep,
) -> list[SharedSessionNotification]:
    """List shared learning sessions delivered to the authenticated user."""
    rows = (
        await session.execute(
            select(SharedSessionAccess, SharedSession, User.username)
            .join(SharedSession, SharedSession.id == SharedSessionAccess.shared_session_id)
            .join(User, User.id == SharedSession.owner_user_id)
            .where(
                SharedSessionAccess.user_id == current_user.id,
                SharedSession.owner_user_id != current_user.id,
            )
            .order_by(SharedSessionAccess.notified_at.desc())
        )
    ).all()

    return [
        SharedSessionNotification(
            shared_session_id=ss.id,
            title=str(
                (ss.snapshot_json or {}).get("conversation", {}).get("title", "Shared Session")
            ),
            owner_username=owner_name,
            target_chat_id=ss.target_chat_id,
            notified_at=acc.notified_at.isoformat(),
            opened_at=acc.opened_at.isoformat() if acc.opened_at else None,
        )
        for acc, ss, owner_name in rows
    ]


@router.get("/sessions/{shared_session_id}", response_model=SharedSessionView)
async def get_shared_session(
    shared_session_id: str,
    current_user: CurrentUserDep,
    session: DbSessionDep,
) -> SharedSessionView:
    """Return read-only shared session snapshot if requester has explicit access."""
    ss = await session.scalar(select(SharedSession).where(SharedSession.id == shared_session_id))
    if ss is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Shared session not found."
        )

    access = await session.scalar(
        select(SharedSessionAccess).where(
            and_(
                SharedSessionAccess.shared_session_id == shared_session_id,
                SharedSessionAccess.user_id == current_user.id,
            )
        )
    )
    if access is None and ss.owner_user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have access to this shared learning session.",
        )

    if access is not None and access.opened_at is None:
        access.opened_at = datetime.now(UTC)
        await session.commit()

    owner = await session.scalar(select(User).where(User.id == ss.owner_user_id))
    return SharedSessionView(
        id=ss.id,
        source_conversation_id=ss.source_conversation_id,
        owner_username=owner.username if owner else "unknown",
        read_only=True,
        created_at=ss.created_at.isoformat(),
        snapshot=ss.snapshot_json,
    )
