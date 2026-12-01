"""Persistent AI conversation history endpoints (separate from social chats)."""

from __future__ import annotations

from typing import Annotated

from apollon_schemas import (
    AttachmentMetadata,
    ConversationCreateRequest,
    ConversationDetail,
    ConversationSummary,
    ConversationUpdateRequest,
    DualChannelResponse,
    MessageRecord,
)
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.bootstrap import ensure_local_student
from app.db.models import Conversation, Message
from app.db.session import get_db_session

router = APIRouter(prefix="/api/v1/conversations", tags=["conversations"])
DbSessionDep = Annotated[AsyncSession, Depends(get_db_session)]


def serialize_conversation(conv: Conversation, message_count: int) -> ConversationSummary:
    return ConversationSummary(
        id=conv.id,
        title=conv.title,
        mode=conv.mode,  # type: ignore[arg-type]
        subject=conv.subject,
        visuals_enabled=conv.visuals_enabled,
        declared_level=conv.declared_level,
        message_count=message_count,
        created_at=conv.created_at.isoformat(),
        updated_at=conv.updated_at.isoformat(),
    )


def serialize_message(msg: Message) -> MessageRecord:
    dual_channel = (
        DualChannelResponse.model_validate(msg.dual_channel_json)
        if msg.dual_channel_json is not None
        else None
    )
    attachments = [AttachmentMetadata.model_validate(item) for item in (msg.attachments_json or [])]
    return MessageRecord(
        id=msg.id,
        conversation_id=msg.conversation_id,
        role=msg.role,  # type: ignore[arg-type]
        raw_text=msg.raw_text,
        input_type=msg.input_type,  # type: ignore[arg-type]
        dual_channel=dual_channel,
        attachments=attachments,
        created_at=msg.created_at.isoformat(),
    )


@router.get("", response_model=list[ConversationSummary])
async def list_conversations(
    session: DbSessionDep,
    q: str = Query(default="", max_length=120),
) -> list[ConversationSummary]:
    """List persistent AI conversations ordered by most recently updated."""
    user = await ensure_local_student(session)
    stmt = (
        select(Conversation, func.count(Message.id))
        .outerjoin(Message, Message.conversation_id == Conversation.id)
        .where(Conversation.user_id == user.id)
        .group_by(Conversation.id)
        .order_by(Conversation.updated_at.desc(), Conversation.created_at.desc())
    )
    search_term = q.strip()
    if search_term:
        like_expr = f"%{search_term}%"
        stmt = stmt.where(
            or_(
                Conversation.title.ilike(like_expr),
                Conversation.subject.ilike(like_expr),
            )
        )

    rows = (await session.execute(stmt)).all()
    return [serialize_conversation(conv, int(count)) for conv, count in rows]


@router.post("", response_model=ConversationDetail, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    payload: ConversationCreateRequest,
    session: DbSessionDep,
) -> ConversationDetail:
    """Create a new persistent AI learning conversation."""
    user = await ensure_local_student(session)
    conv = Conversation(
        user_id=user.id,
        title=(payload.title or "").strip() or "New Learning Session",
        mode=payload.mode,
        visuals_enabled=payload.visuals_enabled,
        declared_level=payload.declared_level,
    )
    session.add(conv)
    await session.commit()
    await session.refresh(conv)
    return ConversationDetail(
        **serialize_conversation(conv, 0).model_dump(),
        messages=[],
    )


@router.get("/{conversation_id}", response_model=ConversationDetail)
async def get_conversation(conversation_id: str, session: DbSessionDep) -> ConversationDetail:
    """Fetch a single conversation with all persisted messages."""
    user = await ensure_local_student(session)
    conv = await session.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id, Conversation.user_id == user.id
        )
    )
    if conv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    msgs = (
        await session.scalars(
            select(Message)
            .where(Message.conversation_id == conv.id)
            .order_by(Message.created_at.asc())
        )
    ).all()

    return ConversationDetail(
        **serialize_conversation(conv, len(msgs)).model_dump(),
        messages=[serialize_message(m) for m in msgs],
    )


@router.patch("/{conversation_id}", response_model=ConversationSummary)
async def update_conversation(
    conversation_id: str,
    payload: ConversationUpdateRequest,
    session: DbSessionDep,
) -> ConversationSummary:
    """Rename or update settings on a persisted conversation."""
    user = await ensure_local_student(session)
    conv = await session.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id, Conversation.user_id == user.id
        )
    )
    if conv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    if payload.title is not None:
        conv.title = payload.title.strip()
    if payload.mode is not None:
        conv.mode = payload.mode
    if payload.visuals_enabled is not None:
        conv.visuals_enabled = payload.visuals_enabled
    if payload.declared_level is not None:
        conv.declared_level = payload.declared_level

    await session.commit()
    await session.refresh(conv)
    count = (
        await session.scalar(
            select(func.count(Message.id)).where(Message.conversation_id == conv.id)
        )
        or 0
    )
    return serialize_conversation(conv, int(count))


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(conversation_id: str, session: DbSessionDep) -> Response:
    """Delete a conversation and its messages/diagnostics."""
    user = await ensure_local_student(session)
    conv = await session.scalar(
        select(Conversation).where(
            Conversation.id == conversation_id, Conversation.user_id == user.id
        )
    )
    if conv is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found")

    await session.delete(conv)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
