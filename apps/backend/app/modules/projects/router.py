"""Project API endpoints."""

import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import CurrentUser, InstructorUser
from app.models.project import ComparisonMode, SubmissionStatus
from app.models.user import UserRole
from app.repositories.course import CourseRepository, ModuleRepository
from app.repositories.project import (
    ProjectRepository,
    TestCaseRepository,
    ProjectSubmissionRepository,
)
from app.schemas.common import ApiResponse
from app.schemas.project import (
    ProjectCreate,
    ProjectUpdate,
    ProjectResponse,
    ProjectDetailResponse,
    ProjectStudentResponse,
    TestCaseCreate,
    TestCaseUpdate,
    TestCaseResponse,
    TestCasePublicResponse,
    SubmissionCreate,
    SubmissionResponse,
    SubmissionDetailResponse,
    SubmissionHistoryItem,
    SubmissionTestResults,
    TestResultItem,
    ModuleProjectStatus,
)
from app.services.judge0 import Judge0Service, Judge0Error

logger = logging.getLogger(__name__)

router = APIRouter()


# ============== Project CRUD Endpoints ==============


@router.post("", response_model=ApiResponse[ProjectResponse], status_code=status.HTTP_201_CREATED)
async def create_project(
    project_data: ProjectCreate,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ProjectResponse]:
    """Create a new project for a module (instructor only)."""
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)
    project_repo = ProjectRepository(db)

    # Verify module exists
    module = await module_repo.get_by_id(project_data.module_id)
    if not module or module.deleted_at:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Module not found",
        )

    # Check permissions
    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to create a project for this module",
        )

    # Check if module already has a project
    existing = await project_repo.get_by_module(project_data.module_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This module already has a project",
        )

    project = await project_repo.create(**project_data.model_dump())

    return ApiResponse(
        data=ProjectResponse(
            id=project.id,
            module_id=project.module_id,
            title=project.title,
            description=project.description,
            starter_code=project.starter_code,
            language=project.language,
            comparison_mode=project.comparison_mode,
            created_at=project.created_at,
            updated_at=project.updated_at,
            test_case_count=0,
        )
    )


@router.get("/{project_id}", response_model=ApiResponse[ProjectStudentResponse])
async def get_project(
    project_id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ProjectStudentResponse]:
    """Get a project (student view - no expected outputs)."""
    project_repo = ProjectRepository(db)

    project = await project_repo.get_with_test_cases(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    test_cases = [
        TestCasePublicResponse(
            id=tc.id,
            name=tc.name,
            is_hidden=tc.is_hidden,
            order_index=tc.order_index,
        )
        for tc in sorted(project.test_cases, key=lambda x: x.order_index)
    ]

    return ApiResponse(
        data=ProjectStudentResponse(
            id=project.id,
            module_id=project.module_id,
            title=project.title,
            description=project.description,
            starter_code=project.starter_code,
            language=project.language,
            comparison_mode=project.comparison_mode,
            created_at=project.created_at,
            updated_at=project.updated_at,
            test_case_count=len(test_cases),
            test_cases=test_cases,
        )
    )


@router.get("/{project_id}/full", response_model=ApiResponse[ProjectDetailResponse])
async def get_project_full(
    project_id: UUID,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ProjectDetailResponse]:
    """Get a project with full test case details (instructor only)."""
    project_repo = ProjectRepository(db)
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    project = await project_repo.get_with_test_cases(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    # Check permissions
    module = await module_repo.get_by_id(project.module_id)
    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    test_cases = [
        TestCaseResponse.model_validate(tc)
        for tc in sorted(project.test_cases, key=lambda x: x.order_index)
    ]

    return ApiResponse(
        data=ProjectDetailResponse(
            id=project.id,
            module_id=project.module_id,
            title=project.title,
            description=project.description,
            starter_code=project.starter_code,
            language=project.language,
            comparison_mode=project.comparison_mode,
            created_at=project.created_at,
            updated_at=project.updated_at,
            test_case_count=len(test_cases),
            test_cases=test_cases,
        )
    )


@router.patch("/{project_id}", response_model=ApiResponse[ProjectResponse])
async def update_project(
    project_id: UUID,
    project_data: ProjectUpdate,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ProjectResponse]:
    """Update a project (instructor only)."""
    project_repo = ProjectRepository(db)
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    project = await project_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    # Check permissions
    module = await module_repo.get_by_id(project.module_id)
    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    update_data = project_data.model_dump(exclude_unset=True)
    if update_data:
        project = await project_repo.update(project_id, **update_data)

    test_case_count = await project_repo.get_test_case_count(project_id)

    return ApiResponse(
        data=ProjectResponse(
            id=project.id,
            module_id=project.module_id,
            title=project.title,
            description=project.description,
            starter_code=project.starter_code,
            language=project.language,
            comparison_mode=project.comparison_mode,
            created_at=project.created_at,
            updated_at=project.updated_at,
            test_case_count=test_case_count,
        )
    )


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: UUID,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """Delete a project (instructor only)."""
    project_repo = ProjectRepository(db)
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    project = await project_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    # Check permissions
    module = await module_repo.get_by_id(project.module_id)
    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    await project_repo.delete(project_id)


# ============== Test Case Endpoints ==============


@router.post(
    "/{project_id}/test-cases",
    response_model=ApiResponse[TestCaseResponse],
    status_code=status.HTTP_201_CREATED,
)
async def create_test_case(
    project_id: UUID,
    test_case_data: TestCaseCreate,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[TestCaseResponse]:
    """Create a new test case for a project (instructor only)."""
    project_repo = ProjectRepository(db)
    test_case_repo = TestCaseRepository(db)
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    project = await project_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    # Check permissions
    module = await module_repo.get_by_id(project.module_id)
    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    # Auto-set order_index if not provided
    if test_case_data.order_index == 0:
        max_index = await test_case_repo.get_max_order_index(project_id)
        test_case_data.order_index = max_index + 1

    test_case = await test_case_repo.create(
        project_id=project_id,
        **test_case_data.model_dump(),
    )

    return ApiResponse(data=TestCaseResponse.model_validate(test_case))


@router.patch(
    "/test-cases/{test_case_id}",
    response_model=ApiResponse[TestCaseResponse],
)
async def update_test_case(
    test_case_id: UUID,
    test_case_data: TestCaseUpdate,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[TestCaseResponse]:
    """Update a test case (instructor only)."""
    test_case_repo = TestCaseRepository(db)
    project_repo = ProjectRepository(db)
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    test_case = await test_case_repo.get_by_id(test_case_id)
    if not test_case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test case not found",
        )

    # Check permissions
    project = await project_repo.get_by_id(test_case.project_id)
    module = await module_repo.get_by_id(project.module_id)
    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    update_data = test_case_data.model_dump(exclude_unset=True)
    if update_data:
        test_case = await test_case_repo.update(test_case_id, **update_data)

    return ApiResponse(data=TestCaseResponse.model_validate(test_case))


@router.delete("/test-cases/{test_case_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_test_case(
    test_case_id: UUID,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """Delete a test case (instructor only)."""
    test_case_repo = TestCaseRepository(db)
    project_repo = ProjectRepository(db)
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    test_case = await test_case_repo.get_by_id(test_case_id)
    if not test_case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Test case not found",
        )

    # Check permissions
    project = await project_repo.get_by_id(test_case.project_id)
    module = await module_repo.get_by_id(project.module_id)
    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    await test_case_repo.delete(test_case_id)


# ============== Submission Endpoints ==============


def compare_outputs(actual: str, expected: str, mode: ComparisonMode) -> bool:
    """Compare actual output with expected output using the specified mode."""
    if mode == ComparisonMode.EXACT:
        return actual == expected

    if mode == ComparisonMode.IGNORE_TRAILING_WHITESPACE:
        return actual.rstrip() == expected.rstrip()

    if mode == ComparisonMode.IGNORE_ALL_WHITESPACE:
        return "".join(actual.split()) == "".join(expected.split())

    if mode == ComparisonMode.UNORDERED_LINES:
        actual_lines = sorted(line.strip() for line in actual.strip().split("\n"))
        expected_lines = sorted(line.strip() for line in expected.strip().split("\n"))
        return actual_lines == expected_lines

    if mode == ComparisonMode.NUMERIC_TOLERANCE:
        try:
            actual_num = float(actual.strip())
            expected_num = float(expected.strip())
            return abs(actual_num - expected_num) < 1e-6
        except ValueError:
            return actual.rstrip() == expected.rstrip()

    return actual.rstrip() == expected.rstrip()


@router.post("/{project_id}/submit", response_model=ApiResponse[SubmissionDetailResponse])
async def submit_project(
    project_id: UUID,
    submission_data: SubmissionCreate,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[SubmissionDetailResponse]:
    """Submit code for grading against all test cases."""
    project_repo = ProjectRepository(db)
    test_case_repo = TestCaseRepository(db)
    submission_repo = ProjectSubmissionRepository(db)

    project = await project_repo.get_with_test_cases(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    if not project.test_cases:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Project has no test cases configured",
        )

    # Create submission record
    submission = await submission_repo.create_submission(
        user_id=current_user.id,
        project_id=project_id,
        code=submission_data.code,
    )

    # Update status to running
    submission.status = SubmissionStatus.RUNNING
    await db.flush()

    # Run code against all test cases
    judge0 = Judge0Service()
    results: list[TestResultItem] = []
    all_passed = True
    passed_count = 0

    for test_case in sorted(project.test_cases, key=lambda x: x.order_index):
        try:
            result = await judge0.run_test_case(
                code=submission_data.code,
                language=project.language,
                stdin=test_case.input or "",
                expected_output=test_case.expected_output,
            )

            # Check if output matches using comparison mode
            actual_output = result.get("stdout") or ""
            passed = compare_outputs(
                actual_output, test_case.expected_output, project.comparison_mode
            )

            if passed:
                passed_count += 1
            else:
                all_passed = False

            results.append(
                TestResultItem(
                    test_case_id=test_case.id,
                    test_case_name=test_case.name,
                    passed=passed,
                    is_hidden=test_case.is_hidden,
                    output=actual_output if not test_case.is_hidden else None,
                    expected_output=test_case.expected_output if not test_case.is_hidden else None,
                    error=result.get("stderr") or result.get("compile_output"),
                    time_seconds=result.get("time"),
                    memory_kb=result.get("memory"),
                )
            )

        except Judge0Error as e:
            all_passed = False
            results.append(
                TestResultItem(
                    test_case_id=test_case.id,
                    test_case_name=test_case.name,
                    passed=False,
                    is_hidden=test_case.is_hidden,
                    output=None,
                    expected_output=None,
                    error=str(e),
                    time_seconds=None,
                    memory_kb=None,
                )
            )

    # Determine final status
    if all_passed:
        final_status = SubmissionStatus.PASSED
    else:
        final_status = SubmissionStatus.FAILED

    # Build test results dict for storage
    test_results_dict = {
        str(r.test_case_id): {
            "passed": r.passed,
            "output": r.output,
            "error": r.error,
            "time": r.time_seconds,
            "memory": r.memory_kb,
        }
        for r in results
    }

    # Update submission
    submission = await submission_repo.update_submission_result(
        submission_id=submission.id,
        status=final_status,
        passed=all_passed,
        test_results=test_results_dict,
    )

    test_results = SubmissionTestResults(
        total_tests=len(results),
        passed_tests=passed_count,
        failed_tests=len(results) - passed_count,
        results=results,
    )

    return ApiResponse(
        data=SubmissionDetailResponse(
            id=submission.id,
            project_id=submission.project_id,
            user_id=submission.user_id,
            code=submission.code,
            status=submission.status,
            passed=submission.passed,
            submitted_at=submission.submitted_at,
            completed_at=submission.completed_at,
            test_results=test_results,
        )
    )


@router.get("/{project_id}/submissions", response_model=ApiResponse[list[SubmissionHistoryItem]])
async def get_submission_history(
    project_id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
) -> ApiResponse[list[SubmissionHistoryItem]]:
    """Get the current user's submission history for a project."""
    project_repo = ProjectRepository(db)
    submission_repo = ProjectSubmissionRepository(db)

    project = await project_repo.get_by_id(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    submissions = await submission_repo.get_user_submissions(
        current_user.id, project_id, skip=skip, limit=limit
    )

    result = []
    for sub in submissions:
        test_results = sub.test_results or {}
        passed_tests = sum(1 for r in test_results.values() if r.get("passed"))
        total_tests = len(test_results)

        result.append(
            SubmissionHistoryItem(
                id=sub.id,
                status=sub.status,
                passed=sub.passed,
                submitted_at=sub.submitted_at,
                completed_at=sub.completed_at,
                passed_tests=passed_tests,
                total_tests=total_tests,
            )
        )

    return ApiResponse(data=result)


@router.get(
    "/{project_id}/submissions/{submission_id}",
    response_model=ApiResponse[SubmissionDetailResponse],
)
async def get_submission_detail(
    project_id: UUID,
    submission_id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[SubmissionDetailResponse]:
    """Get detailed results for a specific submission."""
    project_repo = ProjectRepository(db)
    submission_repo = ProjectSubmissionRepository(db)
    test_case_repo = TestCaseRepository(db)

    project = await project_repo.get_with_test_cases(project_id)
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )

    submission = await submission_repo.get_by_id(submission_id)
    if not submission or submission.project_id != project_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Submission not found",
        )

    # Only allow viewing own submissions (unless instructor/admin)
    if submission.user_id != current_user.id and current_user.role not in [
        UserRole.INSTRUCTOR,
        UserRole.ADMIN,
    ]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    # Build test results from stored data
    test_case_map = {str(tc.id): tc for tc in project.test_cases}
    stored_results = submission.test_results or {}

    results = []
    passed_count = 0
    for tc_id, result_data in stored_results.items():
        tc = test_case_map.get(tc_id)
        if tc:
            passed = result_data.get("passed", False)
            if passed:
                passed_count += 1
            results.append(
                TestResultItem(
                    test_case_id=tc.id,
                    test_case_name=tc.name,
                    passed=passed,
                    is_hidden=tc.is_hidden,
                    output=result_data.get("output") if not tc.is_hidden else None,
                    expected_output=tc.expected_output if not tc.is_hidden else None,
                    error=result_data.get("error"),
                    time_seconds=result_data.get("time"),
                    memory_kb=result_data.get("memory"),
                )
            )

    test_results = SubmissionTestResults(
        total_tests=len(results),
        passed_tests=passed_count,
        failed_tests=len(results) - passed_count,
        results=results,
    )

    return ApiResponse(
        data=SubmissionDetailResponse(
            id=submission.id,
            project_id=submission.project_id,
            user_id=submission.user_id,
            code=submission.code,
            status=submission.status,
            passed=submission.passed,
            submitted_at=submission.submitted_at,
            completed_at=submission.completed_at,
            test_results=test_results,
        )
    )


# ============== Module Project Status Endpoint ==============


@router.get("/module/{module_id}/status", response_model=ApiResponse[ModuleProjectStatus])
async def get_module_project_status(
    module_id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[ModuleProjectStatus]:
    """Get the project status for a module."""
    module_repo = ModuleRepository(db)
    project_repo = ProjectRepository(db)
    submission_repo = ProjectSubmissionRepository(db)

    module = await module_repo.get_by_id(module_id)
    if not module or module.deleted_at:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Module not found",
        )

    project = await project_repo.get_by_module(module_id)

    if not project:
        return ApiResponse(
            data=ModuleProjectStatus(
                module_id=module_id,
                has_project=False,
                project_id=None,
                project_title=None,
                completed=False,
                best_submission_id=None,
                submission_count=0,
            )
        )

    # Get submission info
    best_submission = await submission_repo.get_best_submission(current_user.id, project.id)
    submission_count = await submission_repo.get_submission_count(current_user.id, project.id)
    completed = best_submission is not None

    return ApiResponse(
        data=ModuleProjectStatus(
            module_id=module_id,
            has_project=True,
            project_id=project.id,
            project_title=project.title,
            completed=completed,
            best_submission_id=best_submission.id if best_submission else None,
            submission_count=submission_count,
        )
    )
