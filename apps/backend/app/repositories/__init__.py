"""Repository pattern for data access."""

from app.repositories.base import BaseRepository
from app.repositories.user import UserRepository
from app.repositories.course import (
    CourseRepository,
    ModuleRepository,
    SectionRepository,
    EnrollmentRepository,
)

__all__ = [
    "BaseRepository",
    "UserRepository",
    "CourseRepository",
    "ModuleRepository",
    "SectionRepository",
    "EnrollmentRepository",
]
