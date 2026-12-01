"""Phase 6 social, authentication, messaging, group, and shared-session schemas."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username: str = Field(min_length=3, max_length=64, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: str = Field(min_length=5, max_length=255)
    password: str = Field(min_length=8, max_length=128)
    display_name: str = Field(min_length=1, max_length=120)
    academic_status: str = Field(default="Student", max_length=120)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    username_or_email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)


class AuthUserSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    username: str
    email: str
    display_name: str


class AuthTokenResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: AuthUserSummary


class SocialPrivacySettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    discoverable: bool = True
    allow_messages_from: Literal["everyone", "followers"] = "everyone"
    allow_session_shares: bool = True


class SocialProfileView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str
    username: str
    display_name: str
    avatar_url: str | None = None
    bio: str
    description: str
    academic_status: str
    educational_interests: list[str]
    research_interests: list[str]
    followers_count: int = Field(ge=0)
    following_count: int = Field(ge=0)
    is_following: bool = False
    privacy_settings: SocialPrivacySettings


class ProfileUpdateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    display_name: str | None = Field(default=None, min_length=1, max_length=120)
    avatar_url: str | None = Field(default=None, max_length=512)
    bio: str | None = Field(default=None, max_length=280)
    description: str | None = Field(default=None, max_length=4000)
    academic_status: str | None = Field(default=None, max_length=120)
    educational_interests: list[str] | None = None
    research_interests: list[str] | None = None
    privacy_settings: SocialPrivacySettings | None = None


class DirectChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    target_user_id: str = Field(min_length=1)


class GroupCreateRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=140)
    description: str = Field(default="", max_length=1000)
    member_ids: list[str] = Field(default_factory=list)
    max_members: int = Field(default=200, ge=2, le=200)


class GroupAddMemberRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user_id: str = Field(min_length=1)


class ChatRoomSummary(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    type: Literal["direct", "group"]
    title: str
    group_id: str | None = None
    member_count: int = Field(ge=1)
    max_members: int | None = None
    last_message_preview: str | None = None
    last_message_at: str | None = None


class SendChatMessageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    body: str = Field(min_length=1, max_length=4000)
    attachment_asset_id: str | None = None


class SocialChatMessage(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    chat_id: str
    sender_id: str
    sender_username: str
    message_type: Literal["text", "attachment", "shared_session"]
    body: str
    attachment_asset_id: str | None = None
    shared_session_id: str | None = None
    delivery_status: Literal["sent", "delivered", "read"]
    created_at: str


class ShareSessionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    conversation_id: str = Field(min_length=1)
    target_chat_id: str = Field(min_length=1)
    confirmed: bool


class SharedSessionNotification(BaseModel):
    model_config = ConfigDict(extra="forbid")

    shared_session_id: str
    title: str
    owner_username: str
    target_chat_id: str
    notified_at: str
    opened_at: str | None = None


class SharedSessionView(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    source_conversation_id: str
    owner_username: str
    read_only: Literal[True] = True
    created_at: str
    snapshot: dict[str, Any]
