"""Project-related schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.project import ComparisonMode, SubmissionStatus


# Test Case schemas
class TestCaseBase(BaseModel):
    """Base test case schema."""

    name: str = Field(min_length=1, max_length=255)
    input: str | None = None
    expected_output: str
    is_hidden: bool = True


class TestCaseCreate(TestCaseBase):
    """Schema for creating a test case."""

    order_index: int = 0


class TestCaseUpdate(BaseModel):
    """Schema for updating a test case."""

    name: str | None = Field(default=None, min_length=1, max_length=255)
    input: str | None = None
    expected_output: str | None = None
    is_hidden: bool | None = None
    order_index: int | None = None


class TestCaseResponse(TestCaseBase):
    """Schema for test case response (for instructors)."""

    id: UUID
    project_id: UUID
    order_index: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class TestCasePublicResponse(BaseModel):
    """Schema for test case response (for students - no expected output)."""

    id: UUID
    name: str
    is_hidden: bool
    order_index: int

    model_config = {"from_attributes": True}


# Project schemas
class ProjectBase(BaseModel):
    """Base project schema."""

    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    starter_code: str | None = None
    language: str = "python"
    comparison_mode: ComparisonMode = ComparisonMode.IGNORE_TRAILING_WHITESPACE


class ProjectCreate(ProjectBase):
    """Schema for creating a project."""

    module_id: UUID


class ProjectUpdate(BaseModel):
    """Schema for updating a project."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    starter_code: str | None = None
    language: str | None = None
    comparison_mode: ComparisonMode | None = None


class ProjectResponse(ProjectBase):
    """Schema for project response."""

    id: UUID
    module_id: UUID
    created_at: datetime
    updated_at: datetime
    test_case_count: int = 0

    model_config = {"from_attributes": True}


class ProjectDetailResponse(ProjectResponse):
    """Schema for project detail with test cases (for instructors)."""

    test_cases: list[TestCaseResponse] = []


class ProjectStudentResponse(ProjectResponse):
    """Schema for project detail (for students)."""

    test_cases: list[TestCasePublicResponse] = []


# Test Result schemas
class TestResultItem(BaseModel):
    """Schema for a single test result."""

    test_case_id: UUID
    test_case_name: str
    passed: bool
    is_hidden: bool
    output: str | None = None
    expected_output: str | None = None  # Only shown for non-hidden tests
    error: str | None = None
    time_seconds: float | None = None
    memory_kb: int | None = None


class SubmissionTestResults(BaseModel):
    """Schema for all test results in a submission."""

    total_tests: int
    passed_tests: int
    failed_tests: int
    results: list[TestResultItem]


# Submission schemas
class SubmissionCreate(BaseModel):
    """Schema for creating a submission."""

    code: str = Field(min_length=1, max_length=65536)


class SubmissionResponse(BaseModel):
    """Schema for submission response."""

    id: UUID
    project_id: UUID
    user_id: UUID
    status: SubmissionStatus
    passed: bool
    submitted_at: datetime
    completed_at: datetime | None

    model_config = {"from_attributes": True}


class SubmissionDetailResponse(SubmissionResponse):
    """Schema for submission with test results."""

    code: str
    test_results: SubmissionTestResults | None


class SubmissionHistoryItem(BaseModel):
    """Schema for submission history list item."""

    id: UUID
    status: SubmissionStatus
    passed: bool
    submitted_at: datetime
    completed_at: datetime | None
    passed_tests: int
    total_tests: int

    model_config = {"from_attributes": True}


# Module Project Status
class ModuleProjectStatus(BaseModel):
    """Schema for module project status."""

    module_id: UUID
    has_project: bool
    project_id: UUID | None
    project_title: str | None
    completed: bool
    best_submission_id: UUID | None
    submission_count: int


# Rebuild models for forward references
ProjectDetailResponse.model_rebuild()
ProjectStudentResponse.model_rebuild()
