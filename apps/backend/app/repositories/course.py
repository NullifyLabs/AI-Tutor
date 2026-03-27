"""Course repository with course-specific queries."""

from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.course import Course, Module, Section, CourseLevel
from app.models.progress import Enrollment, SectionProgress
from app.repositories.base import BaseRepository


class CourseRepository(BaseRepository[Course]):
    """Repository for Course model."""

    def __init__(self, session: AsyncSession):
        super().__init__(Course, session)

    async def get_by_slug(self, slug: str) -> Course | None:
        """Get a course by slug."""
        result = await self.session.execute(
            select(Course).where(Course.slug == slug, Course.deleted_at.is_(None))
        )
        return result.scalar_one_or_none()

    async def get_published(
        self,
        *,
        language: str | None = None,
        level: CourseLevel | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Course]:
        """Get published courses with optional filtering."""
        query = select(Course).where(
            Course.is_published == True,  # noqa: E712
            Course.deleted_at.is_(None),
        )

        if language:
            query = query.where(Course.language == language)
        if level:
            query = query.where(Course.level == level)

        query = query.order_by(Course.created_at.desc()).offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def get_with_modules(self, course_id: UUID) -> Course | None:
        """Get a course with its modules and sections loaded."""
        result = await self.session.execute(
            select(Course)
            .where(Course.id == course_id, Course.deleted_at.is_(None))
            .options(
                selectinload(Course.modules.and_(Module.deleted_at.is_(None)))
                .selectinload(Module.sections.and_(Section.deleted_at.is_(None)))
            )
        )
        return result.scalar_one_or_none()

    async def get_by_instructor(
        self, instructor_id: UUID, *, skip: int = 0, limit: int = 20
    ) -> list[Course]:
        """Get courses by instructor."""
        result = await self.session.execute(
            select(Course)
            .where(Course.instructor_id == instructor_id, Course.deleted_at.is_(None))
            .order_by(Course.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def slug_exists(self, slug: str, exclude_id: UUID | None = None) -> bool:
        """Check if a slug already exists."""
        query = select(func.count()).select_from(Course).where(Course.slug == slug)
        if exclude_id:
            query = query.where(Course.id != exclude_id)
        result = await self.session.execute(query)
        return (result.scalar() or 0) > 0


class ModuleRepository(BaseRepository[Module]):
    """Repository for Module model."""

    def __init__(self, session: AsyncSession):
        super().__init__(Module, session)

    async def get_by_course(self, course_id: UUID) -> list[Module]:
        """Get all modules for a course."""
        result = await self.session.execute(
            select(Module)
            .where(Module.course_id == course_id, Module.deleted_at.is_(None))
            .order_by(Module.order_index)
        )
        return list(result.scalars().all())

    async def get_with_sections(self, module_id: UUID) -> Module | None:
        """Get a module with its sections loaded."""
        result = await self.session.execute(
            select(Module)
            .where(Module.id == module_id, Module.deleted_at.is_(None))
            .options(selectinload(Module.sections.and_(Section.deleted_at.is_(None))))
        )
        return result.scalar_one_or_none()

    async def get_max_order_index(self, course_id: UUID) -> int:
        """Get the maximum order index for modules in a course."""
        result = await self.session.execute(
            select(func.max(Module.order_index)).where(
                Module.course_id == course_id, Module.deleted_at.is_(None)
            )
        )
        return result.scalar() or -1


class SectionRepository(BaseRepository[Section]):
    """Repository for Section model."""

    def __init__(self, session: AsyncSession):
        super().__init__(Section, session)

    async def get_by_module(self, module_id: UUID) -> list[Section]:
        """Get all sections for a module."""
        result = await self.session.execute(
            select(Section)
            .where(Section.module_id == module_id, Section.deleted_at.is_(None))
            .order_by(Section.order_index)
        )
        return list(result.scalars().all())

    async def get_with_quiz(self, section_id: UUID) -> Section | None:
        """Get a section with its quiz relationship loaded."""
        from app.models.quiz import Quiz
        result = await self.session.execute(
            select(Section)
            .where(Section.id == section_id, Section.deleted_at.is_(None))
            .options(selectinload(Section.quiz))
        )
        return result.scalar_one_or_none()

    async def get_max_order_index(self, module_id: UUID) -> int:
        """Get the maximum order index for sections in a module."""
        result = await self.session.execute(
            select(func.max(Section.order_index)).where(
                Section.module_id == module_id, Section.deleted_at.is_(None)
            )
        )
        return result.scalar() or -1


class EnrollmentRepository(BaseRepository[Enrollment]):
    """Repository for Enrollment model."""

    def __init__(self, session: AsyncSession):
        super().__init__(Enrollment, session)

    async def get_by_user_and_course(
        self, user_id: UUID, course_id: UUID
    ) -> Enrollment | None:
        """Get enrollment for a specific user and course."""
        result = await self.session.execute(
            select(Enrollment).where(
                Enrollment.user_id == user_id, Enrollment.course_id == course_id
            )
        )
        return result.scalar_one_or_none()

    async def get_user_enrollments(
        self, user_id: UUID, *, active_only: bool = True, skip: int = 0, limit: int = 20
    ) -> list[Enrollment]:
        """Get all enrollments for a user."""
        query = select(Enrollment).where(Enrollment.user_id == user_id)

        if active_only:
            query = query.where(Enrollment.is_active == True)  # noqa: E712

        query = query.order_by(Enrollment.enrolled_at.desc()).offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def is_enrolled(self, user_id: UUID, course_id: UUID) -> bool:
        """Check if a user is enrolled in a course."""
        enrollment = await self.get_by_user_and_course(user_id, course_id)
        return enrollment is not None and enrollment.is_active

    async def get_course_enrollment_count(self, course_id: UUID) -> int:
        """Get the number of active enrollments for a course."""
        result = await self.session.execute(
            select(func.count())
            .select_from(Enrollment)
            .where(
                Enrollment.course_id == course_id,
                Enrollment.is_active == True,  # noqa: E712
            )
        )
        return result.scalar() or 0
