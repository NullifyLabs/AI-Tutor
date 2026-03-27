"""Quiz and QuizQuestion models."""

import enum
import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class QuestionType(str, enum.Enum):
    """Quiz question types."""

    MULTIPLE_CHOICE = "multiple_choice"
    MULTI_SELECT = "multi_select"
    CODE_OUTPUT = "code_output"


class Quiz(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Quiz model - one quiz per section."""

    __tablename__ = "quizzes"

    section_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("sections.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
    )
    title: Mapped[str | None] = mapped_column(String(255), nullable=True)
    pass_threshold: Mapped[float] = mapped_column(Float, default=0.8, nullable=False)

    # Relationships
    section: Mapped["Section"] = relationship("Section", back_populates="quiz")
    questions: Mapped[list["QuizQuestion"]] = relationship(
        "QuizQuestion",
        back_populates="quiz",
        cascade="all, delete-orphan",
        order_by="QuizQuestion.order_index",
    )
    attempts: Mapped[list["QuizAttempt"]] = relationship(
        "QuizAttempt",
        back_populates="quiz",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Quiz for section {self.section_id}>"


class QuizQuestion(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Quiz question model."""

    __tablename__ = "quiz_questions"

    quiz_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("quizzes.id", ondelete="CASCADE"),
        nullable=False,
    )
    question_type: Mapped[QuestionType] = mapped_column(
        Enum(QuestionType),
        nullable=False,
    )
    question_text: Mapped[str] = mapped_column(Text, nullable=False)
    # JSONB for flexible option storage:
    # multiple_choice/multi_select: [{"id": "a", "text": "Option A"}, ...]
    # code_output: {"code": "print(1+1)", "language": "python"}
    options: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    # Correct answer(s):
    # multiple_choice: "a"
    # multi_select: ["a", "c"]
    # code_output: "2"
    correct_answer: Mapped[dict] = mapped_column(JSONB, nullable=False)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    points: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    # Relationships
    quiz: Mapped["Quiz"] = relationship("Quiz", back_populates="questions")

    def __repr__(self) -> str:
        return f"<QuizQuestion {self.question_type.value}>"


class QuizAttempt(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Quiz attempt - tracks a user's attempt at a quiz."""

    __tablename__ = "quiz_attempts"

    quiz_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("quizzes.id", ondelete="CASCADE"),
        nullable=False,
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
    )
    # User's answers: {"question_id": "answer" or ["answer1", "answer2"]}
    answers: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    score: Mapped[float] = mapped_column(Float, nullable=False)
    passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    completed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
    )

    # Relationships
    quiz: Mapped["Quiz"] = relationship("Quiz", back_populates="attempts")
    user: Mapped["User"] = relationship("User", back_populates="quiz_attempts")

    def __repr__(self) -> str:
        return f"<QuizAttempt user={self.user_id} score={self.score}>"


# Forward references
from app.models.course import Section  # noqa: E402
from app.models.user import User  # noqa: E402
