"""Course API endpoints."""

from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import CurrentUser, InstructorUser
from app.models.course import CourseLevel
from app.models.user import UserRole
from app.repositories.course import (
    CourseRepository,
    ModuleRepository,
    SectionRepository,
    EnrollmentRepository,
)
from app.schemas.common import ApiResponse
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

router = APIRouter()


# ============== Course Endpoints ==============


@router.get("", response_model=ApiResponse[list[CourseListResponse]])
async def list_courses(
    db: Annotated[AsyncSession, Depends(get_db)],
    language: str | None = None,
    level: CourseLevel | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
) -> ApiResponse[list[CourseListResponse]]:
    """List all published courses."""
    course_repo = CourseRepository(db)
    courses = await course_repo.get_published(
        language=language, level=level, skip=skip, limit=limit
    )

    # Get module/section counts
    result = []
    for course in courses:
        course_with_modules = await course_repo.get_with_modules(course.id)
        module_count = len(course_with_modules.modules) if course_with_modules else 0
        section_count = sum(
            len(m.sections) for m in (course_with_modules.modules if course_with_modules else [])
        )
        result.append(
            CourseListResponse(
                **CourseResponse.model_validate(course).model_dump(),
                module_count=module_count,
                section_count=section_count,
            )
        )

    return ApiResponse(data=result)


@router.get("/my-courses", response_model=ApiResponse[list[CourseResponse]])
async def list_my_courses(
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
) -> ApiResponse[list[CourseResponse]]:
    """List courses created by the current instructor."""
    course_repo = CourseRepository(db)
    courses = await course_repo.get_by_instructor(
        current_user.id, skip=skip, limit=limit
    )
    return ApiResponse(data=[CourseResponse.model_validate(c) for c in courses])


@router.post("", response_model=ApiResponse[CourseResponse], status_code=status.HTTP_201_CREATED)
async def create_course(
    course_data: CourseCreate,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[CourseResponse]:
    """Create a new course (instructor only)."""
    course_repo = CourseRepository(db)

    # Check if slug exists
    if await course_repo.slug_exists(course_data.slug):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A course with this slug already exists",
        )

    course = await course_repo.create(
        **course_data.model_dump(),
        instructor_id=current_user.id,
    )

    return ApiResponse(data=CourseResponse.model_validate(course))


@router.get("/{course_id}", response_model=ApiResponse[CourseDetailResponse])
async def get_course(
    course_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[CourseDetailResponse]:
    """Get a course with its modules and sections."""
    course_repo = CourseRepository(db)
    course = await course_repo.get_with_modules(course_id)

    if not course:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found",
        )

    # Build response with modules
    modules = [
        ModuleResponse.model_validate(m)
        for m in sorted(course.modules, key=lambda x: x.order_index)
    ]

    return ApiResponse(
        data=CourseDetailResponse(
            **CourseResponse.model_validate(course).model_dump(),
            modules=modules,
        )
    )


@router.patch("/{course_id}", response_model=ApiResponse[CourseResponse])
async def update_course(
    course_id: UUID,
    course_data: CourseUpdate,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[CourseResponse]:
    """Update a course (owner or admin only)."""
    course_repo = CourseRepository(db)
    course = await course_repo.get_by_id(course_id)

    if not course or course.deleted_at:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found",
        )

    # Check ownership
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to update this course",
        )

    update_data = course_data.model_dump(exclude_unset=True)
    if update_data:
        course = await course_repo.update(course_id, **update_data)

    return ApiResponse(data=CourseResponse.model_validate(course))


@router.delete("/{course_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_course(
    course_id: UUID,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """Soft delete a course (owner or admin only)."""
    course_repo = CourseRepository(db)
    course = await course_repo.get_by_id(course_id)

    if not course or course.deleted_at:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Course not found",
        )

    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to delete this course",
        )

    await course_repo.soft_delete(course_id)


# ============== Module Endpoints ==============


@router.post(
    "/{course_id}/modules",
    response_model=ApiResponse[ModuleResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_module(
    course_id: UUID,
    module_data: ModuleCreate,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ModuleResponse]:
    """Create a new module in a course."""
    course_repo = CourseRepository(db)
    module_repo = ModuleRepository(db)

    course = await course_repo.get_by_id(course_id)
    if not course or course.deleted_at:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")

    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    # Auto-set order_index if not provided
    if module_data.order_index == 0:
        max_index = await module_repo.get_max_order_index(course_id)
        module_data.order_index = max_index + 1

    module = await module_repo.create(course_id=course_id, **module_data.model_dump())
    return ApiResponse(data=ModuleResponse.model_validate(module))


@router.get("/{course_id}/modules", response_model=ApiResponse[list[ModuleResponse]])
async def list_modules(
    course_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[list[ModuleResponse]]:
    """List all modules in a course."""
    module_repo = ModuleRepository(db)
    modules = await module_repo.get_by_course(course_id)
    return ApiResponse(data=[ModuleResponse.model_validate(m) for m in modules])


@router.get("/modules/{module_id}", response_model=ApiResponse[ModuleDetailResponse])
async def get_module(
    module_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ModuleDetailResponse]:
    """Get a module with its sections."""
    module_repo = ModuleRepository(db)
    module = await module_repo.get_with_sections(module_id)

    if not module:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Module not found")

    sections = [
        SectionResponse.model_validate(s)
        for s in sorted(module.sections, key=lambda x: x.order_index)
    ]

    return ApiResponse(
        data=ModuleDetailResponse(
            **ModuleResponse.model_validate(module).model_dump(),
            sections=sections,
        )
    )


@router.patch("/modules/{module_id}", response_model=ApiResponse[ModuleResponse])
async def update_module(
    module_id: UUID,
    module_data: ModuleUpdate,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ModuleResponse]:
    """Update a module."""
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    module = await module_repo.get_by_id(module_id)
    if not module or module.deleted_at:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Module not found")

    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    update_data = module_data.model_dump(exclude_unset=True)
    if update_data:
        module = await module_repo.update(module_id, **update_data)

    return ApiResponse(data=ModuleResponse.model_validate(module))


@router.delete("/modules/{module_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_module(
    module_id: UUID,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """Soft delete a module."""
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    module = await module_repo.get_by_id(module_id)
    if not module or module.deleted_at:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Module not found")

    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    await module_repo.soft_delete(module_id)


# ============== Section Endpoints ==============


@router.post(
    "/modules/{module_id}/sections",
    response_model=ApiResponse[SectionResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_section(
    module_id: UUID,
    section_data: SectionCreate,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[SectionResponse]:
    """Create a new section in a module."""
    module_repo = ModuleRepository(db)
    section_repo = SectionRepository(db)
    course_repo = CourseRepository(db)

    module = await module_repo.get_by_id(module_id)
    if not module or module.deleted_at:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Module not found")

    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    if section_data.order_index == 0:
        max_index = await section_repo.get_max_order_index(module_id)
        section_data.order_index = max_index + 1

    section = await section_repo.create(module_id=module_id, **section_data.model_dump())
    return ApiResponse(data=SectionResponse.model_validate(section))


@router.get("/modules/{module_id}/sections", response_model=ApiResponse[list[SectionResponse]])
async def list_sections(
    module_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[list[SectionResponse]]:
    """List all sections in a module."""
    section_repo = SectionRepository(db)
    sections = await section_repo.get_by_module(module_id)
    return ApiResponse(data=[SectionResponse.model_validate(s) for s in sections])


@router.get("/sections/{section_id}", response_model=ApiResponse[SectionDetailResponse])
async def get_section(
    section_id: UUID,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[SectionDetailResponse]:
    """Get a section with its details."""
    section_repo = SectionRepository(db)
    section = await section_repo.get_with_quiz(section_id)

    if not section or section.deleted_at:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found")

    return ApiResponse(
        data=SectionDetailResponse(
            **SectionResponse.model_validate(section).model_dump(),
            has_quiz=section.quiz is not None,
            quiz_id=section.quiz.id if section.quiz else None,
        )
    )


@router.patch("/sections/{section_id}", response_model=ApiResponse[SectionResponse])
async def update_section(
    section_id: UUID,
    section_data: SectionUpdate,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[SectionResponse]:
    """Update a section."""
    section_repo = SectionRepository(db)
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    section = await section_repo.get_by_id(section_id)
    if not section or section.deleted_at:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found")

    module = await module_repo.get_by_id(section.module_id)
    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    update_data = section_data.model_dump(exclude_unset=True)
    if update_data:
        section = await section_repo.update(section_id, **update_data)

    return ApiResponse(data=SectionResponse.model_validate(section))


@router.delete("/sections/{section_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_section(
    section_id: UUID,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """Soft delete a section."""
    section_repo = SectionRepository(db)
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    section = await section_repo.get_by_id(section_id)
    if not section or section.deleted_at:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found")

    module = await module_repo.get_by_id(section.module_id)
    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied")

    await section_repo.soft_delete(section_id)


# ============== Enrollment Endpoints ==============


@router.post("/{course_id}/enroll", response_model=ApiResponse[EnrollmentResponse])
async def enroll_in_course(
    course_id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[EnrollmentResponse]:
    """Enroll the current user in a course."""
    course_repo = CourseRepository(db)
    enrollment_repo = EnrollmentRepository(db)

    course = await course_repo.get_by_id(course_id)
    if not course or course.deleted_at or not course.is_published:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")

    # Check if already enrolled
    existing = await enrollment_repo.get_by_user_and_course(current_user.id, course_id)
    if existing:
        if existing.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Already enrolled in this course",
            )
        # Reactivate enrollment
        enrollment = await enrollment_repo.update(existing.id, is_active=True)
    else:
        enrollment = await enrollment_repo.create(
            user_id=current_user.id,
            course_id=course_id,
            enrolled_at=datetime.now(timezone.utc),
        )

    return ApiResponse(data=EnrollmentResponse.model_validate(enrollment))


@router.delete("/{course_id}/enroll", status_code=status.HTTP_204_NO_CONTENT)
async def unenroll_from_course(
    course_id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """Unenroll the current user from a course."""
    enrollment_repo = EnrollmentRepository(db)

    enrollment = await enrollment_repo.get_by_user_and_course(current_user.id, course_id)
    if not enrollment or not enrollment.is_active:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Not enrolled in this course",
        )

    await enrollment_repo.update(enrollment.id, is_active=False)


@router.get("/enrollments/me", response_model=ApiResponse[list[EnrollmentWithCourse]])
async def get_my_enrollments(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
) -> ApiResponse[list[EnrollmentWithCourse]]:
    """Get current user's enrollments with course details."""
    enrollment_repo = EnrollmentRepository(db)
    course_repo = CourseRepository(db)

    enrollments = await enrollment_repo.get_user_enrollments(
        current_user.id, skip=skip, limit=limit
    )

    result = []
    for enrollment in enrollments:
        course = await course_repo.get_with_modules(enrollment.course_id)
        if course:
            module_count = len(course.modules)
            section_count = sum(len(m.sections) for m in course.modules)
            result.append(
                EnrollmentWithCourse(
                    **EnrollmentResponse.model_validate(enrollment).model_dump(),
                    course=CourseListResponse(
                        **CourseResponse.model_validate(course).model_dump(),
                        module_count=module_count,
                        section_count=section_count,
                    ),
                )
            )

    return ApiResponse(data=result)


@router.get("/{course_id}/progress", response_model=ApiResponse[CourseProgressResponse])
async def get_course_progress(
    course_id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[CourseProgressResponse]:
    """Get the current user's progress in a course."""
    from app.repositories.quiz import SectionProgressRepository

    course_repo = CourseRepository(db)
    enrollment_repo = EnrollmentRepository(db)
    progress_repo = SectionProgressRepository(db)

    # Check enrollment
    if not await enrollment_repo.is_enrolled(current_user.id, course_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not enrolled in this course",
        )

    course = await course_repo.get_with_modules(course_id)
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")

    # Collect all section IDs
    all_section_ids = []
    module_section_ids = {}  # module_id -> list of section_ids
    for module in course.modules:
        section_ids = [s.id for s in module.sections]
        all_section_ids.extend(section_ids)
        module_section_ids[module.id] = section_ids

    total_sections = len(all_section_ids)
    total_modules = len(course.modules)

    # Query completed sections
    completed_sections = await progress_repo.get_completed_section_count(
        current_user.id, all_section_ids
    )

    # Count completed modules (all sections in module must be passed)
    completed_modules = 0
    user_progress = await progress_repo.get_user_section_progress(current_user.id, all_section_ids)
    completed_section_set = {p.section_id for p in user_progress if p.quiz_passed}

    for module_id, section_ids in module_section_ids.items():
        if section_ids and all(sid in completed_section_set for sid in section_ids):
            completed_modules += 1

    progress_percent = (completed_sections / total_sections * 100) if total_sections > 0 else 0

    return ApiResponse(
        data=CourseProgressResponse(
            course_id=course_id,
            total_sections=total_sections,
            completed_sections=completed_sections,
            total_modules=total_modules,
            completed_modules=completed_modules,
            progress_percent=round(progress_percent, 1),
        )
    )
