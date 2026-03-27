"""Project, TestCase, and ProjectSubmission models."""

import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ComparisonMode(str, enum.Enum):
    """Output comparison modes for test cases."""

    EXACT = "exact"
    IGNORE_TRAILING_WHITESPACE = "ignore_trailing_whitespace"
    IGNORE_ALL_WHITESPACE = "ignore_all_whitespace"
    NUMERIC_TOLERANCE = "numeric_tolerance"
    UNORDERED_LINES = "unordered_lines"


class SubmissionStatus(str, enum.Enum):
    """Project submission status."""

    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    ERROR = "error"
    TIMEOUT = "timeout"


class Project(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Project model - one project per module."""

    __tablename__ = "projects"

    module_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("modules.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)  # Markdown
    starter_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    language: Mapped[str] = mapped_column(String(50), nullable=False, default="python")
    comparison_mode: Mapped[ComparisonMode] = mapped_column(
        Enum(ComparisonMode),
        default=ComparisonMode.IGNORE_TRAILING_WHITESPACE,
        nullable=False,
    )

    # Relationships
    module: Mapped["Module"] = relationship("Module", back_populates="project")
    test_cases: Mapped[list["TestCase"]] = relationship(
        "TestCase",
        back_populates="project",
        cascade="all, delete-orphan",
        order_by="TestCase.order_index",
    )
    submissions: Mapped[list["ProjectSubmission"]] = relationship(
        "ProjectSubmission",
        back_populates="project",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Project {self.title}>"


class TestCase(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Test case for a project."""

    __tablename__ = "test_cases"

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    input: Mapped[str | None] = mapped_column(Text, nullable=True)
    expected_output: Mapped[str] = mapped_column(Text, nullable=False)
    is_hidden: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="test_cases")

    def __repr__(self) -> str:
        return f"<TestCase {self.name}>"


class ProjectSubmission(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Project submission - a user's code submission for grading."""

    __tablename__ = "project_submissions"

    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    code: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[SubmissionStatus] = mapped_column(
        Enum(SubmissionStatus),
        default=SubmissionStatus.PENDING,
        nullable=False,
    )
    # Test results: {"test_case_id": {"passed": true, "output": "...", "error": null}}
    test_results: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    # Relationships
    project: Mapped["Project"] = relationship("Project", back_populates="submissions")
    user: Mapped["User"] = relationship("User", back_populates="project_submissions")

    def __repr__(self) -> str:
        return f"<ProjectSubmission user={self.user_id} status={self.status.value}>"


# Forward references
from app.models.course import Module  # noqa: E402
from app.models.user import User  # noqa: E402
