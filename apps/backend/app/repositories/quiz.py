"""Quiz repository with quiz-specific queries."""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, func, and_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.quiz import Quiz, QuizQuestion, QuizAttempt
from app.models.progress import SectionProgress
from app.repositories.base import BaseRepository


class QuizRepository(BaseRepository[Quiz]):
    """Repository for Quiz model."""

    def __init__(self, session: AsyncSession):
        super().__init__(Quiz, session)

    async def get_by_section(self, section_id: UUID) -> Quiz | None:
        """Get a quiz by section ID."""
        result = await self.session.execute(
            select(Quiz).where(Quiz.section_id == section_id)
        )
        return result.scalar_one_or_none()

    async def get_with_questions(self, quiz_id: UUID) -> Quiz | None:
        """Get a quiz with its questions loaded."""
        result = await self.session.execute(
            select(Quiz)
            .where(Quiz.id == quiz_id)
            .options(selectinload(Quiz.questions))
        )
        return result.scalar_one_or_none()

    async def get_question_count(self, quiz_id: UUID) -> int:
        """Get the number of questions in a quiz."""
        result = await self.session.execute(
            select(func.count())
            .select_from(QuizQuestion)
            .where(QuizQuestion.quiz_id == quiz_id)
        )
        return result.scalar() or 0

    async def get_total_points(self, quiz_id: UUID) -> int:
        """Get the total points for a quiz."""
        result = await self.session.execute(
            select(func.sum(QuizQuestion.points)).where(
                QuizQuestion.quiz_id == quiz_id
            )
        )
        return result.scalar() or 0


class QuizQuestionRepository(BaseRepository[QuizQuestion]):
    """Repository for QuizQuestion model."""

    def __init__(self, session: AsyncSession):
        super().__init__(QuizQuestion, session)

    async def get_by_quiz(self, quiz_id: UUID) -> list[QuizQuestion]:
        """Get all questions for a quiz."""
        result = await self.session.execute(
            select(QuizQuestion)
            .where(QuizQuestion.quiz_id == quiz_id)
            .order_by(QuizQuestion.order_index)
        )
        return list(result.scalars().all())

    async def get_max_order_index(self, quiz_id: UUID) -> int:
        """Get the maximum order index for questions in a quiz."""
        result = await self.session.execute(
            select(func.max(QuizQuestion.order_index)).where(
                QuizQuestion.quiz_id == quiz_id
            )
        )
        return result.scalar() or -1


class QuizAttemptRepository(BaseRepository[QuizAttempt]):
    """Repository for QuizAttempt model."""

    def __init__(self, session: AsyncSession):
        super().__init__(QuizAttempt, session)

    async def get_user_attempts(
        self,
        user_id: UUID,
        quiz_id: UUID,
        *,
        skip: int = 0,
        limit: int = 10,
    ) -> list[QuizAttempt]:
        """Get all attempts for a user on a quiz."""
        result = await self.session.execute(
            select(QuizAttempt)
            .where(
                QuizAttempt.user_id == user_id,
                QuizAttempt.quiz_id == quiz_id,
            )
            .order_by(QuizAttempt.completed_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_best_attempt(
        self, user_id: UUID, quiz_id: UUID
    ) -> QuizAttempt | None:
        """Get the best attempt for a user on a quiz."""
        result = await self.session.execute(
            select(QuizAttempt)
            .where(
                QuizAttempt.user_id == user_id,
                QuizAttempt.quiz_id == quiz_id,
            )
            .order_by(QuizAttempt.score.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def get_attempt_count(self, user_id: UUID, quiz_id: UUID) -> int:
        """Get the number of attempts for a user on a quiz."""
        result = await self.session.execute(
            select(func.count())
            .select_from(QuizAttempt)
            .where(
                QuizAttempt.user_id == user_id,
                QuizAttempt.quiz_id == quiz_id,
            )
        )
        return result.scalar() or 0

    async def has_passed(self, user_id: UUID, quiz_id: UUID) -> bool:
        """Check if a user has passed a quiz."""
        result = await self.session.execute(
            select(func.count())
            .select_from(QuizAttempt)
            .where(
                QuizAttempt.user_id == user_id,
                QuizAttempt.quiz_id == quiz_id,
                QuizAttempt.passed == True,  # noqa: E712
            )
        )
        return (result.scalar() or 0) > 0

    async def create_attempt(
        self,
        user_id: UUID,
        quiz_id: UUID,
        answers: dict,
        score: float,
        passed: bool,
    ) -> QuizAttempt:
        """Create a new quiz attempt."""
        attempt = QuizAttempt(
            user_id=user_id,
            quiz_id=quiz_id,
            answers=answers,
            score=score,
            passed=passed,
            completed_at=datetime.now(timezone.utc),
        )
        self.session.add(attempt)
        await self.session.flush()
        await self.session.refresh(attempt)
        return attempt


class SectionProgressRepository(BaseRepository[SectionProgress]):
    """Repository for SectionProgress model."""

    def __init__(self, session: AsyncSession):
        super().__init__(SectionProgress, session)

    async def get_by_user_and_section(
        self, user_id: UUID, section_id: UUID
    ) -> SectionProgress | None:
        """Get progress for a user on a section."""
        result = await self.session.execute(
            select(SectionProgress).where(
                SectionProgress.user_id == user_id,
                SectionProgress.section_id == section_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_user_section_progress(
        self, user_id: UUID, section_ids: list[UUID]
    ) -> list[SectionProgress]:
        """Get progress for a user on multiple sections."""
        if not section_ids:
            return []

        result = await self.session.execute(
            select(SectionProgress).where(
                SectionProgress.user_id == user_id,
                SectionProgress.section_id.in_(section_ids),
            )
        )
        return list(result.scalars().all())

    async def mark_quiz_passed(
        self, user_id: UUID, section_id: UUID
    ) -> SectionProgress:
        """Mark a section's quiz as passed."""
        progress = await self.get_by_user_and_section(user_id, section_id)

        if progress:
            progress.quiz_passed = True
            progress.quiz_passed_at = datetime.now(timezone.utc)
            await self.session.flush()
            await self.session.refresh(progress)
        else:
            progress = SectionProgress(
                user_id=user_id,
                section_id=section_id,
                quiz_passed=True,
                quiz_passed_at=datetime.now(timezone.utc),
            )
            self.session.add(progress)
            await self.session.flush()
            await self.session.refresh(progress)

        return progress

    async def get_completed_section_count(
        self, user_id: UUID, section_ids: list[UUID]
    ) -> int:
        """Count completed sections for a user."""
        if not section_ids:
            return 0

        result = await self.session.execute(
            select(func.count())
            .select_from(SectionProgress)
            .where(
                SectionProgress.user_id == user_id,
                SectionProgress.section_id.in_(section_ids),
                SectionProgress.quiz_passed == True,  # noqa: E712
            )
        )
        return result.scalar() or 0
