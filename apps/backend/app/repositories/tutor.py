"""Tutor repository for conversation and message queries."""

from datetime import datetime, timezone, timedelta
from uuid import UUID

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.tutor import Conversation, Message, MessageRole
from app.repositories.base import BaseRepository


class ConversationRepository(BaseRepository[Conversation]):
    """Repository for Conversation model."""

    def __init__(self, session: AsyncSession):
        super().__init__(Conversation, session)

    async def get_by_user(
        self,
        user_id: UUID,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Conversation]:
        """Get all conversations for a user."""
        result = await self.session.execute(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.updated_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_with_messages(
        self,
        conversation_id: UUID,
        message_limit: int = 50,
    ) -> Conversation | None:
        """Get a conversation with its messages loaded."""
        result = await self.session.execute(
            select(Conversation)
            .where(Conversation.id == conversation_id)
            .options(selectinload(Conversation.messages))
        )
        conversation = result.scalar_one_or_none()

        if conversation and len(conversation.messages) > message_limit:
            # Only return the most recent messages
            conversation.messages = conversation.messages[-message_limit:]

        return conversation

    async def get_user_conversation(
        self,
        user_id: UUID,
        conversation_id: UUID,
    ) -> Conversation | None:
        """Get a conversation ensuring it belongs to the user."""
        result = await self.session.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def create_conversation(
        self,
        user_id: UUID,
        title: str | None = None,
        section_id: UUID | None = None,
    ) -> Conversation:
        """Create a new conversation."""
        conversation = Conversation(
            user_id=user_id,
            title=title,
            section_id=section_id,
            message_count=0,
        )
        self.session.add(conversation)
        await self.session.flush()
        await self.session.refresh(conversation)
        return conversation

    async def increment_message_count(self, conversation_id: UUID) -> None:
        """Increment the message count for a conversation."""
        conversation = await self.get_by_id(conversation_id)
        if conversation:
            conversation.message_count += 1
            await self.session.flush()

    async def count_user_conversations(self, user_id: UUID) -> int:
        """Count total conversations for a user."""
        result = await self.session.execute(
            select(func.count())
            .select_from(Conversation)
            .where(Conversation.user_id == user_id)
        )
        return result.scalar() or 0

    async def get_by_section(
        self,
        user_id: UUID,
        section_id: UUID,
    ) -> Conversation | None:
        """Get a user's conversation for a specific section."""
        result = await self.session.execute(
            select(Conversation).where(
                Conversation.user_id == user_id,
                Conversation.section_id == section_id,
            )
        )
        return result.scalar_one_or_none()


class MessageRepository(BaseRepository[Message]):
    """Repository for Message model."""

    def __init__(self, session: AsyncSession):
        super().__init__(Message, session)

    async def get_by_conversation(
        self,
        conversation_id: UUID,
        *,
        skip: int = 0,
        limit: int = 50,
    ) -> list[Message]:
        """Get messages for a conversation."""
        result = await self.session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at)
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_recent_messages(
        self,
        conversation_id: UUID,
        limit: int = 20,
    ) -> list[Message]:
        """Get the most recent messages for context."""
        result = await self.session.execute(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        messages = list(result.scalars().all())
        # Reverse to get chronological order
        messages.reverse()
        return messages

    async def create_message(
        self,
        conversation_id: UUID,
        role: MessageRole,
        content: str,
        shared_code: str | None = None,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
    ) -> Message:
        """Create a new message."""
        message = Message(
            conversation_id=conversation_id,
            role=role,
            content=content,
            shared_code=shared_code,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
        )
        self.session.add(message)
        await self.session.flush()
        await self.session.refresh(message)
        return message

    async def count_user_messages_today(self, user_id: UUID) -> int:
        """Count messages sent by user today (for rate limiting)."""
        today_start = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

        result = await self.session.execute(
            select(func.count())
            .select_from(Message)
            .join(Conversation, Message.conversation_id == Conversation.id)
            .where(
                Conversation.user_id == user_id,
                Message.role == MessageRole.USER,
                Message.created_at >= today_start,
            )
        )
        return result.scalar() or 0

    async def get_total_tokens_today(self, user_id: UUID) -> dict[str, int]:
        """Get total tokens used by user today."""
        today_start = datetime.now(timezone.utc).replace(
            hour=0, minute=0, second=0, microsecond=0
        )

        result = await self.session.execute(
            select(
                func.coalesce(func.sum(Message.input_tokens), 0).label("input_tokens"),
                func.coalesce(func.sum(Message.output_tokens), 0).label("output_tokens"),
            )
            .join(Conversation, Message.conversation_id == Conversation.id)
            .where(
                Conversation.user_id == user_id,
                Message.created_at >= today_start,
            )
        )
        row = result.one()
        return {
            "input_tokens": row.input_tokens,
            "output_tokens": row.output_tokens,
        }

    async def get_conversation_token_count(
        self, conversation_id: UUID
    ) -> dict[str, int]:
        """Get total tokens for a conversation."""
        result = await self.session.execute(
            select(
                func.coalesce(func.sum(Message.input_tokens), 0).label("input_tokens"),
                func.coalesce(func.sum(Message.output_tokens), 0).label("output_tokens"),
            ).where(Message.conversation_id == conversation_id)
        )
        row = result.one()
        return {
            "input_tokens": row.input_tokens,
            "output_tokens": row.output_tokens,
        }
