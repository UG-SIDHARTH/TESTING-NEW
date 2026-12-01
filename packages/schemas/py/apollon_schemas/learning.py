"""Phase 2 conversation, attachment, and streaming schemas."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from .contracts import DualChannelResponse, LearningMode
from .education import InterruptContext

InputType = Literal["text", "voice", "image", "document"]


class AttachmentMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    asset_id: str = Field(min_length=1)
    filename: str = Field(min_length=1)
    mime_type: str = Field(min_length=1)
    byte_size: int = Field(ge=0)
    kind: Literal["upload_image", "upload_doc", "audio"]


class ConversationCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, max_length=200)
    mode: LearningMode = "masterclass"
    visuals_enabled: bool = True
    declared_level: str | None = Field(default=None, max_length=120)


class ConversationUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=1, max_length=200)
    mode: LearningMode | None = None
    visuals_enabled: bool | None = None
    declared_level: str | None = Field(default=None, max_length=120)


class ConversationSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    title: str
    mode: LearningMode
    subject: str | None = None
    visuals_enabled: bool
    declared_level: str | None = None
    message_count: int = Field(ge=0)
    created_at: str
    updated_at: str


class MessageRecord(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    conversation_id: str
    role: Literal["user", "assistant", "system"]
    raw_text: str
    input_type: InputType
    dual_channel: DualChannelResponse | None = None
    attachments: list[AttachmentMetadata] = Field(default_factory=list)
    created_at: str


class ConversationDetail(ConversationSummary):
    messages: list[MessageRecord] = Field(default_factory=list)


class ChatTurnRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: str | None = None
    mode: LearningMode = "masterclass"
    message_text: str = Field(default="", max_length=12000)
    input_type: InputType = "text"
    visuals_enabled: bool = True
    declared_level: str | None = Field(default=None, max_length=120)
    attachment_ids: list[str] = Field(default_factory=list)
    interrupt_context: InterruptContext | None = None
