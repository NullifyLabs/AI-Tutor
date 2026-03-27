"""Execution log model for tracking Judge0 executions."""

import enum
import uuid

from sqlalchemy import Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class ExecutionType(str, enum.Enum):
    """Type of code execution."""

    PRACTICE = "practice"  # Free practice run
    SUBMISSION = "submission"  # Project submission test


class ExecutionLog(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Execution log - tracks all code executions for debugging and monitoring."""

    __tablename__ = "execution_logs"

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    execution_type: Mapped[ExecutionType] = mapped_column(
        Enum(ExecutionType),
        nullable=False,
    )
    language: Mapped[str] = mapped_column(String(50), nullable=False)
    # Hash of the code (full code stored in submissions table if applicable)
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    code_size: Mapped[int] = mapped_column(Integer, nullable=False)  # bytes

    # Judge0 response data
    judge0_token: Mapped[str | None] = mapped_column(String(255), nullable=True)
    judge0_status_id: Mapped[int | None] = mapped_column(Integer, nullable=True)
    judge0_status: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Execution metrics
    time_seconds: Mapped[float | None] = mapped_column(Float, nullable=True)
    memory_kb: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Output (truncated if too large)
    stdout: Mapped[str | None] = mapped_column(Text, nullable=True)
    stderr: Mapped[str | None] = mapped_column(Text, nullable=True)
    compile_output: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Full Judge0 response for debugging
    raw_response: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    # Optional link to submission
    submission_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("project_submissions.id", ondelete="SET NULL"),
        nullable=True,
    )

    def __repr__(self) -> str:
        return f"<ExecutionLog {self.execution_type.value} {self.judge0_status}>"
