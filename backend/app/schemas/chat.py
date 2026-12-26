"""Pydantic request and response schemas for Genie conversational AI (`/api/chat`)."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class ChatSendRequest(BaseModel):
    """User turn submitted to POST /api/chat."""

    message_id: str = Field(min_length=1, max_length=128)
    conversation_id: uuid.UUID | None = None
    text: str = Field(min_length=1, max_length=4000)
    input_mode: Literal["text", "voice"] = "text"


class ChatMessageOut(BaseModel):
    """Serialized persisted conversation message."""

    id: uuid.UUID
    role: Literal["user", "assistant"]
    content: str
    client_message_id: str | None = None
    trace_events: list[dict[str, Any]] = Field(default_factory=list)
    cards: list[dict[str, Any]] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


class ConversationStateOut(BaseModel):
    """Full persisted Genie conversation snapshot returned by GET /api/chat."""

    conversation_id: uuid.UUID
    messages: list[ChatMessageOut] = Field(default_factory=list)
    pending_confirmation_id: str | None = None
    last_shown_dish_ids: list[dict[str, Any]] = Field(default_factory=list)
    active_constraints: dict[str, Any] = Field(default_factory=dict)
