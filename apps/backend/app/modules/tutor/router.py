"""AI Tutor API endpoints with streaming support."""

import json
import logging
from datetime import datetime, timezone, timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db, async_session_maker
from app.middleware.auth import CurrentUser
from app.models.tutor import MessageRole
from app.repositories.course import SectionRepository, ModuleRepository, CourseRepository
from app.repositories.tutor import ConversationRepository, MessageRepository
from app.schemas.common import ApiResponse
from app.schemas.tutor import (
    ConversationCreate,
    ConversationUpdate,
    ConversationResponse,
    ConversationWithMessages,
    ChatRequest,
    ChatResponse,
    MessageResponse,
    RateLimitStatus,
    TutorSystemPrompt,
)
from app.services.claude import ClaudeService, ClaudeError

logger = logging.getLogger(__name__)
settings = get_settings()

router = APIRouter()


# ============== Rate Limiting ==============


async def check_rate_limit(
    user_id: UUID,
    message_repo: MessageRepository,
) -> tuple[int, int]:
    """Check if user has exceeded daily rate limit. Returns (used, limit)."""
    used_today = await message_repo.count_user_messages_today(user_id)
    limit = settings.rate_limit_tutor_daily
    return used_today, limit


# ============== Context Building ==============


async def build_tutor_context(
    section_id: UUID | None,
    db: AsyncSession,
) -> TutorSystemPrompt | None:
    """Build learning context from section if provided."""
    if not section_id:
        return None

    section_repo = SectionRepository(db)
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    section = await section_repo.get_by_id(section_id)
    if not section:
        return None

    module = await module_repo.get_by_id(section.module_id)
    course = await course_repo.get_by_id(module.course_id) if module else None

    return TutorSystemPrompt(
        course_title=course.title if course else None,
        module_title=module.title if module else None,
        section_title=section.title,
        section_content=section.content,
        student_level=course.level if course else None,
        language=course.language if course else None,
    )


# ============== Conversation Endpoints ==============


@router.get("/conversations", response_model=ApiResponse[list[ConversationResponse]])
async def list_conversations(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=50),
) -> ApiResponse[list[ConversationResponse]]:
    """Get all conversations for the current user."""
    conv_repo = ConversationRepository(db)
    conversations = await conv_repo.get_by_user(current_user.id, skip=skip, limit=limit)

    return ApiResponse(
        data=[
            ConversationResponse(
                id=c.id,
                user_id=c.user_id,
                section_id=c.section_id,
                title=c.title,
                message_count=c.message_count,
                created_at=c.created_at,
                updated_at=c.updated_at,
            )
            for c in conversations
        ]
    )


@router.post("/conversations", response_model=ApiResponse[ConversationResponse], status_code=status.HTTP_201_CREATED)
async def create_conversation(
    data: ConversationCreate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ConversationResponse]:
    """Create a new conversation."""
    conv_repo = ConversationRepository(db)

    # If section_id provided, check if user already has a conversation for it
    if data.section_id:
        existing = await conv_repo.get_by_section(current_user.id, data.section_id)
        if existing:
            # Return existing conversation instead of creating new one
            return ApiResponse(
                data=ConversationResponse(
                    id=existing.id,
                    user_id=existing.user_id,
                    section_id=existing.section_id,
                    title=existing.title,
                    message_count=existing.message_count,
                    created_at=existing.created_at,
                    updated_at=existing.updated_at,
                )
            )

    conversation = await conv_repo.create_conversation(
        user_id=current_user.id,
        title=data.title,
        section_id=data.section_id,
    )
    await db.commit()

    return ApiResponse(
        data=ConversationResponse(
            id=conversation.id,
            user_id=conversation.user_id,
            section_id=conversation.section_id,
            title=conversation.title,
            message_count=conversation.message_count,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
        )
    )


@router.get("/conversations/{conversation_id}", response_model=ApiResponse[ConversationWithMessages])
async def get_conversation(
    conversation_id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ConversationWithMessages]:
    """Get a conversation with its messages."""
    conv_repo = ConversationRepository(db)

    conversation = await conv_repo.get_user_conversation(current_user.id, conversation_id)
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    # Load messages
    message_repo = MessageRepository(db)
    messages = await message_repo.get_by_conversation(conversation_id)

    return ApiResponse(
        data=ConversationWithMessages(
            id=conversation.id,
            user_id=conversation.user_id,
            section_id=conversation.section_id,
            title=conversation.title,
            message_count=conversation.message_count,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
            messages=[
                MessageResponse(
                    id=m.id,
                    role=m.role.value,
                    content=m.content,
                    shared_code=m.shared_code,
                    input_tokens=m.input_tokens,
                    output_tokens=m.output_tokens,
                    created_at=m.created_at,
                )
                for m in messages
            ],
        )
    )


@router.patch("/conversations/{conversation_id}", response_model=ApiResponse[ConversationResponse])
async def update_conversation(
    conversation_id: UUID,
    data: ConversationUpdate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ConversationResponse]:
    """Update a conversation (title only)."""
    conv_repo = ConversationRepository(db)

    conversation = await conv_repo.get_user_conversation(current_user.id, conversation_id)
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    if data.title is not None:
        conversation.title = data.title
        await db.flush()
        await db.refresh(conversation)

    await db.commit()

    return ApiResponse(
        data=ConversationResponse(
            id=conversation.id,
            user_id=conversation.user_id,
            section_id=conversation.section_id,
            title=conversation.title,
            message_count=conversation.message_count,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
        )
    )


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """Delete a conversation."""
    conv_repo = ConversationRepository(db)

    conversation = await conv_repo.get_user_conversation(current_user.id, conversation_id)
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    await conv_repo.delete(conversation_id)
    await db.commit()


# ============== Chat Endpoints ==============


@router.get("/rate-limit", response_model=ApiResponse[RateLimitStatus])
async def get_rate_limit_status(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[RateLimitStatus]:
    """Get current rate limit status for the user."""
    message_repo = MessageRepository(db)
    used_today, limit = await check_rate_limit(current_user.id, message_repo)

    # Reset at midnight UTC tomorrow
    now = datetime.now(timezone.utc)
    tomorrow_midnight = (now + timedelta(days=1)).replace(
        hour=0, minute=0, second=0, microsecond=0
    )

    return ApiResponse(
        data=RateLimitStatus(
            daily_limit=limit,
            used_today=used_today,
            remaining=max(0, limit - used_today),
            resets_at=tomorrow_midnight,
        )
    )


@router.post("/chat", response_model=ApiResponse[ChatResponse])
async def chat(
    data: ChatRequest,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    conversation_id: UUID | None = Query(None),
) -> ApiResponse[ChatResponse]:
    """Send a message and get a non-streaming response."""
    conv_repo = ConversationRepository(db)
    message_repo = MessageRepository(db)

    # Check rate limit
    used_today, limit = await check_rate_limit(current_user.id, message_repo)
    if used_today >= limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Daily message limit ({limit}) exceeded. Try again tomorrow.",
        )

    # Get or create conversation
    if conversation_id:
        conversation = await conv_repo.get_user_conversation(current_user.id, conversation_id)
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )
    else:
        # Create new conversation
        conversation = await conv_repo.create_conversation(
            user_id=current_user.id,
            section_id=data.section_id,
        )

    # Build context
    context = await build_tutor_context(
        conversation.section_id or data.section_id,
        db,
    )

    # Add code context if provided
    message_content = data.message
    if data.shared_code:
        message_content = f"{data.message}\n\n```\n{data.shared_code}\n```"

    # Get recent messages for context
    recent_messages = await message_repo.get_recent_messages(conversation.id, limit=20)

    # Build message history for Claude
    claude_messages = [
        {"role": m.role.value, "content": m.content}
        for m in recent_messages
    ]
    claude_messages.append({"role": "user", "content": message_content})

    # Save user message
    user_message = await message_repo.create_message(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content=data.message,
        shared_code=data.shared_code,
    )
    await conv_repo.increment_message_count(conversation.id)

    # Get Claude response
    claude_service = ClaudeService()
    try:
        response = await claude_service.chat(claude_messages, context)
    except ClaudeError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )

    # Save assistant message
    assistant_message = await message_repo.create_message(
        conversation_id=conversation.id,
        role=MessageRole.ASSISTANT,
        content=response["content"],
        input_tokens=response["input_tokens"],
        output_tokens=response["output_tokens"],
    )
    await conv_repo.increment_message_count(conversation.id)

    await db.commit()

    return ApiResponse(
        data=ChatResponse(
            message=MessageResponse(
                id=user_message.id,
                role=user_message.role.value,
                content=user_message.content,
                shared_code=user_message.shared_code,
                input_tokens=user_message.input_tokens,
                output_tokens=user_message.output_tokens,
                created_at=user_message.created_at,
            ),
            assistant_message=MessageResponse(
                id=assistant_message.id,
                role=assistant_message.role.value,
                content=assistant_message.content,
                shared_code=assistant_message.shared_code,
                input_tokens=assistant_message.input_tokens,
                output_tokens=assistant_message.output_tokens,
                created_at=assistant_message.created_at,
            ),
            conversation_id=conversation.id,
        )
    )


@router.post("/chat/stream")
async def chat_stream(
    data: ChatRequest,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    conversation_id: UUID | None = Query(None),
) -> StreamingResponse:
    """Send a message and get a streaming response via SSE."""
    conv_repo = ConversationRepository(db)
    message_repo = MessageRepository(db)

    # Check rate limit
    used_today, limit = await check_rate_limit(current_user.id, message_repo)
    if used_today >= limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Daily message limit ({limit}) exceeded. Try again tomorrow.",
        )

    # Get or create conversation
    if conversation_id:
        conversation = await conv_repo.get_user_conversation(current_user.id, conversation_id)
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )
    else:
        conversation = await conv_repo.create_conversation(
            user_id=current_user.id,
            section_id=data.section_id,
        )

    # Build context
    context = await build_tutor_context(
        conversation.section_id or data.section_id,
        db,
    )

    # Build message content
    message_content = data.message
    if data.shared_code:
        message_content = f"{data.message}\n\n```\n{data.shared_code}\n```"

    # Get recent messages for context
    recent_messages = await message_repo.get_recent_messages(conversation.id, limit=20)

    # Build message history for Claude
    claude_messages = [
        {"role": m.role.value, "content": m.content}
        for m in recent_messages
    ]
    claude_messages.append({"role": "user", "content": message_content})

    # Save user message
    user_message = await message_repo.create_message(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content=data.message,
        shared_code=data.shared_code,
    )
    await conv_repo.increment_message_count(conversation.id)
    await db.commit()

    async def event_stream():
        """Generate SSE events."""
        claude_service = ClaudeService()
        full_content = ""

        # Send conversation ID first
        yield f"data: {json.dumps({'type': 'conversation', 'conversation_id': str(conversation.id)})}\n\n"

        try:
            async for chunk in claude_service.chat_stream(claude_messages, context):
                if chunk["type"] == "content":
                    full_content += chunk["content"]
                    yield f"data: {json.dumps({'type': 'content', 'content': chunk['content']})}\n\n"
                elif chunk["type"] == "done":
                    # Save assistant message using a new session
                    async with async_session_maker() as new_db:
                        try:
                            msg_repo = MessageRepository(new_db)
                            cv_repo = ConversationRepository(new_db)

                            await msg_repo.create_message(
                                conversation_id=conversation.id,
                                role=MessageRole.ASSISTANT,
                                content=full_content,
                                input_tokens=chunk.get("input_tokens"),
                                output_tokens=chunk.get("output_tokens"),
                            )
                            await cv_repo.increment_message_count(conversation.id)
                            await new_db.commit()
                        except Exception as e:
                            logger.error(f"Failed to save assistant message: {e}")
                            await new_db.rollback()

                    yield f"data: {json.dumps({'type': 'done', 'input_tokens': chunk.get('input_tokens', 0), 'output_tokens': chunk.get('output_tokens', 0)})}\n\n"
                elif chunk["type"] == "error":
                    yield f"data: {json.dumps({'type': 'error', 'error': chunk['error']})}\n\n"
                    break

        except Exception as e:
            logger.error(f"Streaming error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'error': 'An error occurred during streaming'})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
