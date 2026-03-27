"""Course, Module, and Section models."""

import enum
import uuid

from sqlalchemy import Enum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, SoftDeleteMixin, UUIDPrimaryKeyMixin


class CourseLevel(str, enum.Enum):
    """Course difficulty levels."""

    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class Course(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    """Course model - top-level learning container."""

    __tablename__ = "courses"

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    language: Mapped[str] = mapped_column(String(50), nullable=False, default="python")
    level: Mapped[CourseLevel] = mapped_column(
        Enum(CourseLevel),
        default=CourseLevel.BEGINNER,
        nullable=False,
    )
    is_published: Mapped[bool] = mapped_column(default=False, nullable=False)
    instructor_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    image_url: Mapped[str | None] = mapped_column(String(512), nullable=True)

    # Relationships
    instructor: Mapped["User"] = relationship(
        "User",
        back_populates="courses_created",
        foreign_keys=[instructor_id],
    )
    modules: Mapped[list["Module"]] = relationship(
        "Module",
        back_populates="course",
        cascade="all, delete-orphan",
        order_by="Module.order_index",
    )
    enrollments: Mapped[list["Enrollment"]] = relationship(
        "Enrollment",
        back_populates="course",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Course {self.title}>"


class Module(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    """Module model - a chapter within a course."""

    __tablename__ = "modules"

    course_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Relationships
    course: Mapped["Course"] = relationship("Course", back_populates="modules")
    sections: Mapped[list["Section"]] = relationship(
        "Section",
        back_populates="module",
        cascade="all, delete-orphan",
        order_by="Section.order_index",
    )
    project: Mapped["Project"] = relationship(
        "Project",
        back_populates="module",
        uselist=False,
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Module {self.title}>"


class Section(Base, UUIDPrimaryKeyMixin, TimestampMixin, SoftDeleteMixin):
    """Section model - a lesson within a module."""

    __tablename__ = "sections"

    module_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("modules.id", ondelete="CASCADE"),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)  # Markdown content
    order_index: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Relationships
    module: Mapped["Module"] = relationship("Module", back_populates="sections")
    quiz: Mapped["Quiz"] = relationship(
        "Quiz",
        back_populates="section",
        uselist=False,
        cascade="all, delete-orphan",
    )
    progress: Mapped[list["SectionProgress"]] = relationship(
        "SectionProgress",
        back_populates="section",
        cascade="all, delete-orphan",
    )
    conversations: Mapped[list["Conversation"]] = relationship(
        "Conversation",
        back_populates="section",
    )

    def __repr__(self) -> str:
        return f"<Section {self.title}>"


# Forward references
from app.models.user import User  # noqa: E402
from app.models.progress import Enrollment, SectionProgress  # noqa: E402
from app.models.quiz import Quiz  # noqa: E402
from app.models.project import Project  # noqa: E402
from app.models.tutor import Conversation  # noqa: E402
