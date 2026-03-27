"""Tutor schemas for AI tutor conversations."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class MessageCreate(BaseModel):
    """Schema for creating a new message."""

    content: str = Field(..., min_length=1, max_length=10000)
    shared_code: str | None = Field(default=None, max_length=50000)


class MessageResponse(BaseModel):
    """Schema for message response."""

    id: UUID
    role: str
    content: str
    shared_code: str | None
    input_tokens: int | None
    output_tokens: int | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ConversationCreate(BaseModel):
    """Schema for creating a new conversation."""

    section_id: UUID | None = None
    title: str | None = Field(default=None, max_length=255)


class ConversationUpdate(BaseModel):
    """Schema for updating a conversation."""

    title: str | None = Field(default=None, max_length=255)


class ConversationResponse(BaseModel):
    """Schema for conversation response."""

    id: UUID
    user_id: UUID
    section_id: UUID | None
    title: str | None
    message_count: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ConversationWithMessages(ConversationResponse):
    """Schema for conversation with messages."""

    messages: list[MessageResponse] = []


class ChatRequest(BaseModel):
    """Schema for chat request (send message and get response)."""

    message: str = Field(..., min_length=1, max_length=10000)
    shared_code: str | None = Field(default=None, max_length=50000)
    section_id: UUID | None = None  # Optional context


class ChatResponse(BaseModel):
    """Schema for non-streaming chat response."""

    message: MessageResponse
    assistant_message: MessageResponse
    conversation_id: UUID


class RateLimitStatus(BaseModel):
    """Schema for rate limit status."""

    daily_limit: int
    used_today: int
    remaining: int
    resets_at: datetime


class TutorSystemPrompt(BaseModel):
    """Schema for tutor system prompt context."""

    course_title: str | None = None
    module_title: str | None = None
    section_title: str | None = None
    section_content: str | None = None
    student_level: str | None = None
    language: str | None = None
