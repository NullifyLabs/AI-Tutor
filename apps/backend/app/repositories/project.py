"""Project repository with project-specific queries."""

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.project import Project, TestCase, ProjectSubmission, SubmissionStatus
from app.repositories.base import BaseRepository


class ProjectRepository(BaseRepository[Project]):
    """Repository for Project model."""

    def __init__(self, session: AsyncSession):
        super().__init__(Project, session)

    async def get_by_module(self, module_id: UUID) -> Project | None:
        """Get a project by module ID."""
        result = await self.session.execute(
            select(Project).where(Project.module_id == module_id)
        )
        return result.scalar_one_or_none()

    async def get_with_test_cases(self, project_id: UUID) -> Project | None:
        """Get a project with its test cases loaded."""
        result = await self.session.execute(
            select(Project)
            .where(Project.id == project_id)
            .options(selectinload(Project.test_cases))
        )
        return result.scalar_one_or_none()

    async def get_test_case_count(self, project_id: UUID) -> int:
        """Get the number of test cases for a project."""
        result = await self.session.execute(
            select(func.count())
            .select_from(TestCase)
            .where(TestCase.project_id == project_id)
        )
        return result.scalar() or 0


class TestCaseRepository(BaseRepository[TestCase]):
    """Repository for TestCase model."""

    def __init__(self, session: AsyncSession):
        super().__init__(TestCase, session)

    async def get_by_project(self, project_id: UUID) -> list[TestCase]:
        """Get all test cases for a project."""
        result = await self.session.execute(
            select(TestCase)
            .where(TestCase.project_id == project_id)
            .order_by(TestCase.order_index)
        )
        return list(result.scalars().all())

    async def get_max_order_index(self, project_id: UUID) -> int:
        """Get the maximum order index for test cases in a project."""
        result = await self.session.execute(
            select(func.max(TestCase.order_index)).where(
                TestCase.project_id == project_id
            )
        )
        return result.scalar() or -1


class ProjectSubmissionRepository(BaseRepository[ProjectSubmission]):
    """Repository for ProjectSubmission model."""

    def __init__(self, session: AsyncSession):
        super().__init__(ProjectSubmission, session)

    async def get_user_submissions(
        self,
        user_id: UUID,
        project_id: UUID,
        *,
        skip: int = 0,
        limit: int = 20,
    ) -> list[ProjectSubmission]:
        """Get all submissions for a user on a project."""
        result = await self.session.execute(
            select(ProjectSubmission)
            .where(
                ProjectSubmission.user_id == user_id,
                ProjectSubmission.project_id == project_id,
            )
            .order_by(ProjectSubmission.submitted_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_best_submission(
        self, user_id: UUID, project_id: UUID
    ) -> ProjectSubmission | None:
        """Get the best (passing) submission for a user on a project."""
        result = await self.session.execute(
            select(ProjectSubmission)
            .where(
                ProjectSubmission.user_id == user_id,
                ProjectSubmission.project_id == project_id,
                ProjectSubmission.passed == True,  # noqa: E712
            )
            .order_by(ProjectSubmission.submitted_at.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def get_submission_count(self, user_id: UUID, project_id: UUID) -> int:
        """Get the number of submissions for a user on a project."""
        result = await self.session.execute(
            select(func.count())
            .select_from(ProjectSubmission)
            .where(
                ProjectSubmission.user_id == user_id,
                ProjectSubmission.project_id == project_id,
            )
        )
        return result.scalar() or 0

    async def has_passed(self, user_id: UUID, project_id: UUID) -> bool:
        """Check if a user has passed a project."""
        result = await self.session.execute(
            select(func.count())
            .select_from(ProjectSubmission)
            .where(
                ProjectSubmission.user_id == user_id,
                ProjectSubmission.project_id == project_id,
                ProjectSubmission.passed == True,  # noqa: E712
            )
        )
        return (result.scalar() or 0) > 0

    async def create_submission(
        self,
        user_id: UUID,
        project_id: UUID,
        code: str,
    ) -> ProjectSubmission:
        """Create a new submission."""
        submission = ProjectSubmission(
            user_id=user_id,
            project_id=project_id,
            code=code,
            status=SubmissionStatus.PENDING,
            passed=False,
            submitted_at=datetime.now(timezone.utc),
        )
        self.session.add(submission)
        await self.session.flush()
        await self.session.refresh(submission)
        return submission

    async def update_submission_result(
        self,
        submission_id: UUID,
        status: SubmissionStatus,
        passed: bool,
        test_results: dict,
    ) -> ProjectSubmission | None:
        """Update submission with test results."""
        submission = await self.get_by_id(submission_id)
        if not submission:
            return None

        submission.status = status
        submission.passed = passed
        submission.test_results = test_results
        submission.completed_at = datetime.now(timezone.utc)

        await self.session.flush()
        await self.session.refresh(submission)
        return submission
