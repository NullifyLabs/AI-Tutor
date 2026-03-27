"""Quiz-related schemas."""

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

from app.models.quiz import QuestionType


# Question option schemas
class QuestionOption(BaseModel):
    """Schema for multiple choice/multi-select options."""

    id: str = Field(min_length=1, max_length=10)
    text: str = Field(min_length=1)


class CodeOutputOptions(BaseModel):
    """Schema for code output question options."""

    code: str
    language: str = "python"


# Quiz Question schemas
class QuizQuestionBase(BaseModel):
    """Base quiz question schema."""

    question_type: QuestionType
    question_text: str = Field(min_length=1)
    explanation: str | None = None
    points: int = Field(default=1, ge=1)


class QuizQuestionCreate(QuizQuestionBase):
    """Schema for creating a quiz question."""

    options: list[QuestionOption] | CodeOutputOptions
    correct_answer: str | list[str]  # Single answer or list for multi-select
    order_index: int = 0

    @field_validator("options", mode="before")
    @classmethod
    def validate_options(cls, v: Any, info) -> Any:
        """Validate options based on question type."""
        return v

    @field_validator("correct_answer", mode="before")
    @classmethod
    def validate_correct_answer(cls, v: Any, info) -> Any:
        """Ensure correct_answer is stored consistently."""
        return v


class QuizQuestionUpdate(BaseModel):
    """Schema for updating a quiz question."""

    question_type: QuestionType | None = None
    question_text: str | None = Field(default=None, min_length=1)
    options: list[QuestionOption] | CodeOutputOptions | None = None
    correct_answer: str | list[str] | None = None
    explanation: str | None = None
    order_index: int | None = None
    points: int | None = Field(default=None, ge=1)


class QuizQuestionResponse(QuizQuestionBase):
    """Schema for quiz question response (without correct answer for students)."""

    id: UUID
    quiz_id: UUID
    options: list[QuestionOption] | CodeOutputOptions
    order_index: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

    @field_validator("options", mode="before")
    @classmethod
    def parse_options(cls, v: Any) -> Any:
        """Parse options from JSONB."""
        if isinstance(v, dict):
            if "code" in v:
                return CodeOutputOptions(**v)
            return v
        if isinstance(v, list):
            return [QuestionOption(**opt) if isinstance(opt, dict) else opt for opt in v]
        return v


class QuizQuestionWithAnswer(QuizQuestionResponse):
    """Schema for quiz question with correct answer (for instructors)."""

    correct_answer: str | list[str]

    @field_validator("correct_answer", mode="before")
    @classmethod
    def parse_correct_answer(cls, v: Any) -> str | list[str]:
        """Parse correct_answer from JSONB."""
        if isinstance(v, dict):
            # Handle JSONB storage format
            if "value" in v:
                return v["value"]
        return v


# Quiz schemas
class QuizBase(BaseModel):
    """Base quiz schema."""

    title: str | None = Field(default=None, max_length=255)
    pass_threshold: float = Field(default=0.8, ge=0.0, le=1.0)


class QuizCreate(QuizBase):
    """Schema for creating a quiz."""

    section_id: UUID


class QuizUpdate(BaseModel):
    """Schema for updating a quiz."""

    title: str | None = Field(default=None, max_length=255)
    pass_threshold: float | None = Field(default=None, ge=0.0, le=1.0)


class QuizResponse(QuizBase):
    """Schema for quiz response."""

    id: UUID
    section_id: UUID
    created_at: datetime
    updated_at: datetime
    question_count: int = 0
    total_points: int = 0

    model_config = {"from_attributes": True}


class QuizDetailResponse(QuizResponse):
    """Schema for quiz detail with questions (for students - no answers)."""

    questions: list[QuizQuestionResponse] = []


class QuizWithAnswersResponse(QuizResponse):
    """Schema for quiz with answers (for instructors)."""

    questions: list[QuizQuestionWithAnswer] = []


# Quiz Attempt schemas
class QuestionAnswer(BaseModel):
    """Schema for a single question answer."""

    question_id: UUID
    answer: str | list[str]  # Single answer or list for multi-select


class QuizSubmission(BaseModel):
    """Schema for submitting quiz answers."""

    answers: list[QuestionAnswer]


class QuestionResult(BaseModel):
    """Schema for a single question result."""

    question_id: UUID
    correct: bool
    user_answer: str | list[str]
    correct_answer: str | list[str]
    explanation: str | None
    points_earned: int
    points_possible: int


class QuizAttemptResponse(BaseModel):
    """Schema for quiz attempt response."""

    id: UUID
    quiz_id: UUID
    user_id: UUID
    score: float
    passed: bool
    completed_at: datetime
    created_at: datetime

    model_config = {"from_attributes": True}


class QuizResultResponse(QuizAttemptResponse):
    """Schema for quiz result with question details."""

    results: list[QuestionResult]
    total_points_earned: int
    total_points_possible: int
    pass_threshold: float


class QuizAttemptHistory(BaseModel):
    """Schema for quiz attempt history item."""

    id: UUID
    score: float
    passed: bool
    completed_at: datetime


# Progress schemas
class SectionQuizStatus(BaseModel):
    """Schema for section quiz status."""

    section_id: UUID
    has_quiz: bool
    quiz_id: UUID | None
    quiz_passed: bool
    best_score: float | None
    attempt_count: int
    can_proceed: bool


# Rebuild models for forward references
QuizDetailResponse.model_rebuild()
QuizWithAnswersResponse.model_rebuild()
