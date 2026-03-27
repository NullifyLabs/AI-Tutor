"""Course-related schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.course import CourseLevel


# Course schemas
class CourseBase(BaseModel):
    """Base course schema."""

    title: str = Field(min_length=1, max_length=255)
    description: str | None = None
    language: str = "python"
    level: CourseLevel = CourseLevel.BEGINNER


class CourseCreate(CourseBase):
    """Schema for creating a course."""

    slug: str = Field(min_length=1, max_length=255, pattern=r"^[a-z0-9-]+$")


class CourseUpdate(BaseModel):
    """Schema for updating a course."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    language: str | None = None
    level: CourseLevel | None = None
    is_published: bool | None = None
    image_url: str | None = None


class CourseResponse(CourseBase):
    """Schema for course response."""

    id: UUID
    slug: str
    is_published: bool
    image_url: str | None
    instructor_id: UUID | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CourseListResponse(BaseModel):
    """Schema for course list item."""

    id: UUID
    title: str
    slug: str
    description: str | None
    language: str
    level: CourseLevel
    is_published: bool
    image_url: str | None
    module_count: int = 0
    section_count: int = 0

    model_config = {"from_attributes": True}


class CourseDetailResponse(CourseResponse):
    """Schema for course detail with modules."""

    modules: list["ModuleResponse"] = []


# Module schemas
class ModuleBase(BaseModel):
    """Base module schema."""

    title: str = Field(min_length=1, max_length=255)
    description: str | None = None


class ModuleCreate(ModuleBase):
    """Schema for creating a module."""

    order_index: int = 0


class ModuleUpdate(BaseModel):
    """Schema for updating a module."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    description: str | None = None
    order_index: int | None = None


class ModuleResponse(ModuleBase):
    """Schema for module response."""

    id: UUID
    course_id: UUID
    order_index: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ModuleDetailResponse(ModuleResponse):
    """Schema for module detail with sections."""

    sections: list["SectionResponse"] = []


# Section schemas
class SectionBase(BaseModel):
    """Base section schema."""

    title: str = Field(min_length=1, max_length=255)
    content: str | None = None


class SectionCreate(SectionBase):
    """Schema for creating a section."""

    order_index: int = 0


class SectionUpdate(BaseModel):
    """Schema for updating a section."""

    title: str | None = Field(default=None, min_length=1, max_length=255)
    content: str | None = None
    order_index: int | None = None


class SectionResponse(SectionBase):
    """Schema for section response."""

    id: UUID
    module_id: UUID
    order_index: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class SectionDetailResponse(SectionResponse):
    """Schema for section detail with quiz info."""

    has_quiz: bool = False
    quiz_id: UUID | None = None


# Enrollment schemas
class EnrollmentCreate(BaseModel):
    """Schema for enrolling in a course."""

    course_id: UUID


class EnrollmentResponse(BaseModel):
    """Schema for enrollment response."""

    id: UUID
    user_id: UUID
    course_id: UUID
    enrolled_at: datetime
    completed_at: datetime | None
    is_active: bool

    model_config = {"from_attributes": True}


class EnrollmentWithCourse(EnrollmentResponse):
    """Schema for enrollment with course details."""

    course: CourseListResponse


# Progress schemas
class CourseProgressResponse(BaseModel):
    """Schema for course progress."""

    course_id: UUID
    total_sections: int
    completed_sections: int
    total_modules: int
    completed_modules: int
    progress_percent: float


# Rebuild models for forward references
CourseDetailResponse.model_rebuild()
ModuleDetailResponse.model_rebuild()
