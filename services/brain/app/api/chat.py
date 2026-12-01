"""Streaming AI learning chat endpoint using Server-Sent Events (SSE)."""

from __future__ import annotations

import json
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from typing import Annotated
from uuid import uuid4

from apollon_schemas import (
    MODE_STRATEGY_MAP,
    AttachmentMetadata,
    ChatTurnRequest,
    DiagnosticStateSummary,
)
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.conversations import serialize_conversation, serialize_message
from app.brain import BrainOrchestrator
from app.core.bootstrap import ensure_local_student
from app.db.models import Asset, Conversation, Message
from app.db.session import get_db_session
from app.services.phase2_responder import (
    _advance_masterclass_diagnostic,
    derive_conversation_title,
    infer_subject,
)

router = APIRouter(prefix="/api/v1/chat", tags=["chat"])
DbSessionDep = Annotated[AsyncSession, Depends(get_db_session)]


def _sse_frame(event_name: str, payload: dict) -> str:
    return f"event: {event_name}\ndata: {json.dumps(payload)}\n\n"


@router.post("/stream")
async def stream_chat_turn(
    payload: ChatTurnRequest,
    session: DbSessionDep,
) -> StreamingResponse:
    """Persist user input, stream Brain progress + text deltas, and persist validated output."""
    if not payload.message_text.strip() and not payload.attachment_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide a question, voice note, or attachment.",
        )

    user = await ensure_local_student(session)

    conv: Conversation | None = None
    if payload.conversation_id:
        conv = await session.scalar(
            select(Conversation).where(
                Conversation.id == payload.conversation_id,
                Conversation.user_id == user.id,
            )
        )
        if conv is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found"
            )
        conv.mode = payload.mode
        conv.visuals_enabled = payload.visuals_enabled
        if payload.declared_level is not None:
            conv.declared_level = payload.declared_level
    else:
        conv = Conversation(
            id=str(uuid4()),
            user_id=user.id,
            title=derive_conversation_title(payload.message_text),
            mode=payload.mode,
            visuals_enabled=payload.visuals_enabled,
            declared_level=payload.declared_level,
        )
        session.add(conv)
        await session.flush()

    attachments: list[AttachmentMetadata] = []
    if payload.attachment_ids:
        rows = (
            await session.scalars(
                select(Asset).where(
                    Asset.id.in_(payload.attachment_ids),
                    Asset.owner_user_id == user.id,
                )
            )
        ).all()
        for asset in rows:
            asset.conversation_id = conv.id
            orig_name = (asset.metadata_json or {}).get("original_filename", asset.storage_key)
            attachments.append(
                AttachmentMetadata(
                    asset_id=asset.id,
                    filename=str(orig_name),
                    mime_type=asset.mime_type,
                    byte_size=asset.byte_size,
                    kind=asset.kind,  # type: ignore[arg-type]
                )
            )

    if conv.title == "New Learning Session" and payload.message_text.strip():
        conv.title = derive_conversation_title(payload.message_text)

    user_msg = Message(
        id=str(uuid4()),
        conversation_id=conv.id,
        role="user",
        raw_text=payload.message_text.strip(),
        input_type=payload.input_type,
        attachments_json=[att.model_dump() for att in attachments],
    )
    session.add(user_msg)
    conv.updated_at = datetime.now(UTC)
    await session.commit()
    await session.refresh(conv)
    await session.refresh(user_msg)

    async def event_generator() -> AsyncGenerator[str, None]:
        try:
            yield _sse_frame(
                "meta",
                {
                    "conversation_id": conv.id,
                    "mode": payload.mode,
                    "strategy": MODE_STRATEGY_MAP[payload.mode],
                    "title": conv.title,
                },
            )

            status_queue: list[tuple[str, str]] = []

            async def _collect_status(stage: str, detail: str) -> None:
                status_queue.append((stage, detail))

            diag_state: DiagnosticStateSummary | None = None
            diag_question = ""
            subject = infer_subject(user_msg.raw_text or "")
            if payload.mode == "masterclass":
                yield _sse_frame(
                    "status",
                    {"stage": "diagnostic", "detail": "Updating adaptive diagnostic state..."},
                )
                diag_state, diag_question = await _advance_masterclass_diagnostic(
                    session=session,
                    conversation_id=conv.id,
                    user_id=user.id,
                    subject=subject,
                    user_text=user_msg.raw_text or "Uploaded academic materials",
                )
            elif payload.mode == "direct":
                diag_state = DiagnosticStateSummary(
                    active=False,
                    question_index=0,
                    max_questions=6,
                    question_type="open_ended",
                    status="skipped",
                )

            orchestrator = BrainOrchestrator()
            final_response = await orchestrator.run_turn(
                conversation_id=conv.id,
                user_id=user.id,
                mode=payload.mode,
                user_text=user_msg.raw_text or "Uploaded academic materials",
                attachments=attachments,
                visuals_enabled=payload.visuals_enabled,
                declared_level=payload.declared_level,
                diagnostic_state=diag_state,
                diagnostic_question=diag_question,
                on_status=_collect_status,
            )

            for stage, detail in status_queue:
                yield _sse_frame("status", {"stage": stage, "detail": detail})

            words = final_response.voice_script.text.split(" ")
            for idx in range(0, len(words), 6):
                chunk = " ".join(words[idx : idx + 6])
                suffix = " " if idx + 6 < len(words) else ""
                yield _sse_frame("delta", {"text_chunk": chunk + suffix})

            if not conv.subject:
                conv.subject = subject

            assistant_msg = Message(
                id=final_response.message_id,
                conversation_id=conv.id,
                role="assistant",
                raw_text=final_response.voice_script.text,
                input_type="text",
                dual_channel_json=final_response.model_dump(),
                voice_script_text=final_response.voice_script.text,
                attachments_json=[],
            )
            session.add(assistant_msg)
            conv.updated_at = datetime.now(UTC)
            await session.commit()
            await session.refresh(conv)
            await session.refresh(assistant_msg)

            msg_count = (
                await session.scalar(
                    select(func.count(Message.id)).where(Message.conversation_id == conv.id)
                )
                or 0
            )
            yield _sse_frame(
                "final",
                {
                    "conversation": serialize_conversation(conv, int(msg_count)).model_dump(),
                    "user_message": serialize_message(user_msg).model_dump(),
                    "assistant_message": serialize_message(assistant_msg).model_dump(),
                    "response": final_response.model_dump(),
                },
            )
        except Exception as exc:
            await session.rollback()
            yield _sse_frame("error", {"message": f"Stream error: {exc}"})

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
