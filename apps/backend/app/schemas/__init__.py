"""Pydantic schemas for API request/response validation."""

from app.schemas.common import (
    ApiResponse,
    ApiError,
    PaginatedResponse,
    PaginationMeta,
)
from app.schemas.user import (
    UserCreate,
    UserUpdate,
    UserResponse,
    UserListResponse,
)
from app.schemas.course import (
    CourseCreate,
    CourseUpdate,
    CourseResponse,
    CourseListResponse,
    CourseDetailResponse,
    ModuleCreate,
    ModuleUpdate,
    ModuleResponse,
    ModuleDetailResponse,
    SectionCreate,
    SectionUpdate,
    SectionResponse,
    SectionDetailResponse,
    EnrollmentResponse,
    EnrollmentWithCourse,
    CourseProgressResponse,
)

__all__ = [
    "ApiResponse",
    "ApiError",
    "PaginatedResponse",
    "PaginationMeta",
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    "UserListResponse",
    "CourseCreate",
    "CourseUpdate",
    "CourseResponse",
    "CourseListResponse",
    "CourseDetailResponse",
    "ModuleCreate",
    "ModuleUpdate",
    "ModuleResponse",
    "ModuleDetailResponse",
    "SectionCreate",
    "SectionUpdate",
    "SectionResponse",
    "SectionDetailResponse",
    "EnrollmentResponse",
    "EnrollmentWithCourse",
    "CourseProgressResponse",
]
