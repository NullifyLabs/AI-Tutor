"""Quiz API endpoints."""

from datetime import datetime, timezone
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import CurrentUser, InstructorUser
from app.models.quiz import QuestionType
from app.models.user import UserRole
from app.repositories.course import CourseRepository, SectionRepository, ModuleRepository
from app.repositories.quiz import (
    QuizRepository,
    QuizQuestionRepository,
    QuizAttemptRepository,
    SectionProgressRepository,
)
from app.schemas.common import ApiResponse
from app.schemas.quiz import (
    QuizCreate,
    QuizUpdate,
    QuizResponse,
    QuizDetailResponse,
    QuizWithAnswersResponse,
    QuizQuestionCreate,
    QuizQuestionUpdate,
    QuizQuestionResponse,
    QuizQuestionWithAnswer,
    QuizSubmission,
    QuizResultResponse,
    QuizAttemptResponse,
    QuizAttemptHistory,
    QuestionResult,
    SectionQuizStatus,
)

router = APIRouter()


# ============== Quiz CRUD Endpoints ==============


@router.post("", response_model=ApiResponse[QuizResponse], status_code=status.HTTP_201_CREATED)
async def create_quiz(
    quiz_data: QuizCreate,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[QuizResponse]:
    """Create a new quiz for a section (instructor only)."""
    section_repo = SectionRepository(db)
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)
    quiz_repo = QuizRepository(db)

    # Verify section exists
    section = await section_repo.get_by_id(quiz_data.section_id)
    if not section or section.deleted_at:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Section not found",
        )

    # Check permissions
    module = await module_repo.get_by_id(section.module_id)
    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have permission to create a quiz for this section",
        )

    # Check if section already has a quiz
    existing = await quiz_repo.get_by_section(quiz_data.section_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This section already has a quiz",
        )

    quiz = await quiz_repo.create(**quiz_data.model_dump())

    return ApiResponse(
        data=QuizResponse(
            **{
                "id": quiz.id,
                "section_id": quiz.section_id,
                "title": quiz.title,
                "pass_threshold": quiz.pass_threshold,
                "created_at": quiz.created_at,
                "updated_at": quiz.updated_at,
                "question_count": 0,
                "total_points": 0,
            }
        )
    )


@router.get("/{quiz_id}", response_model=ApiResponse[QuizDetailResponse])
async def get_quiz(
    quiz_id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[QuizDetailResponse]:
    """Get a quiz with its questions (without correct answers for students)."""
    quiz_repo = QuizRepository(db)

    quiz = await quiz_repo.get_with_questions(quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found",
        )

    questions = [
        QuizQuestionResponse(
            id=q.id,
            quiz_id=q.quiz_id,
            question_type=q.question_type,
            question_text=q.question_text,
            options=q.options,
            explanation=None,  # Don't expose explanation before answering
            order_index=q.order_index,
            points=q.points,
            created_at=q.created_at,
            updated_at=q.updated_at,
        )
        for q in sorted(quiz.questions, key=lambda x: x.order_index)
    ]

    question_count = len(questions)
    total_points = sum(q.points for q in questions)

    return ApiResponse(
        data=QuizDetailResponse(
            id=quiz.id,
            section_id=quiz.section_id,
            title=quiz.title,
            pass_threshold=quiz.pass_threshold,
            created_at=quiz.created_at,
            updated_at=quiz.updated_at,
            question_count=question_count,
            total_points=total_points,
            questions=questions,
        )
    )


@router.get("/{quiz_id}/with-answers", response_model=ApiResponse[QuizWithAnswersResponse])
async def get_quiz_with_answers(
    quiz_id: UUID,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[QuizWithAnswersResponse]:
    """Get a quiz with correct answers (instructor only)."""
    quiz_repo = QuizRepository(db)
    section_repo = SectionRepository(db)
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    quiz = await quiz_repo.get_with_questions(quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found",
        )

    # Check permissions
    section = await section_repo.get_by_id(quiz.section_id)
    module = await module_repo.get_by_id(section.module_id)
    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    questions = [
        QuizQuestionWithAnswer(
            id=q.id,
            quiz_id=q.quiz_id,
            question_type=q.question_type,
            question_text=q.question_text,
            options=q.options,
            correct_answer=q.correct_answer.get("value", q.correct_answer)
            if isinstance(q.correct_answer, dict)
            else q.correct_answer,
            explanation=q.explanation,
            order_index=q.order_index,
            points=q.points,
            created_at=q.created_at,
            updated_at=q.updated_at,
        )
        for q in sorted(quiz.questions, key=lambda x: x.order_index)
    ]

    question_count = len(questions)
    total_points = sum(q.points for q in questions)

    return ApiResponse(
        data=QuizWithAnswersResponse(
            id=quiz.id,
            section_id=quiz.section_id,
            title=quiz.title,
            pass_threshold=quiz.pass_threshold,
            created_at=quiz.created_at,
            updated_at=quiz.updated_at,
            question_count=question_count,
            total_points=total_points,
            questions=questions,
        )
    )


@router.patch("/{quiz_id}", response_model=ApiResponse[QuizResponse])
async def update_quiz(
    quiz_id: UUID,
    quiz_data: QuizUpdate,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[QuizResponse]:
    """Update a quiz (instructor only)."""
    quiz_repo = QuizRepository(db)
    section_repo = SectionRepository(db)
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    quiz = await quiz_repo.get_by_id(quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found",
        )

    # Check permissions
    section = await section_repo.get_by_id(quiz.section_id)
    module = await module_repo.get_by_id(section.module_id)
    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    update_data = quiz_data.model_dump(exclude_unset=True)
    if update_data:
        quiz = await quiz_repo.update(quiz_id, **update_data)

    question_count = await quiz_repo.get_question_count(quiz_id)
    total_points = await quiz_repo.get_total_points(quiz_id)

    return ApiResponse(
        data=QuizResponse(
            id=quiz.id,
            section_id=quiz.section_id,
            title=quiz.title,
            pass_threshold=quiz.pass_threshold,
            created_at=quiz.created_at,
            updated_at=quiz.updated_at,
            question_count=question_count,
            total_points=total_points,
        )
    )


@router.delete("/{quiz_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_quiz(
    quiz_id: UUID,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """Delete a quiz (instructor only)."""
    quiz_repo = QuizRepository(db)
    section_repo = SectionRepository(db)
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    quiz = await quiz_repo.get_by_id(quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found",
        )

    # Check permissions
    section = await section_repo.get_by_id(quiz.section_id)
    module = await module_repo.get_by_id(section.module_id)
    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    await quiz_repo.delete(quiz_id)


# ============== Question Endpoints ==============


@router.post(
    "/{quiz_id}/questions",
    response_model=ApiResponse[QuizQuestionWithAnswer],
    status_code=status.HTTP_201_CREATED,
)
async def create_question(
    quiz_id: UUID,
    question_data: QuizQuestionCreate,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[QuizQuestionWithAnswer]:
    """Create a new question for a quiz (instructor only)."""
    quiz_repo = QuizRepository(db)
    question_repo = QuizQuestionRepository(db)
    section_repo = SectionRepository(db)
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    quiz = await quiz_repo.get_by_id(quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found",
        )

    # Check permissions
    section = await section_repo.get_by_id(quiz.section_id)
    module = await module_repo.get_by_id(section.module_id)
    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    # Auto-set order_index if not provided
    if question_data.order_index == 0:
        max_index = await question_repo.get_max_order_index(quiz_id)
        question_data.order_index = max_index + 1

    # Prepare options and correct_answer for storage
    options = (
        question_data.options.model_dump()
        if hasattr(question_data.options, "model_dump")
        else [opt.model_dump() for opt in question_data.options]
    )
    correct_answer = {"value": question_data.correct_answer}

    question = await question_repo.create(
        quiz_id=quiz_id,
        question_type=question_data.question_type,
        question_text=question_data.question_text,
        options=options,
        correct_answer=correct_answer,
        explanation=question_data.explanation,
        order_index=question_data.order_index,
        points=question_data.points,
    )

    return ApiResponse(
        data=QuizQuestionWithAnswer(
            id=question.id,
            quiz_id=question.quiz_id,
            question_type=question.question_type,
            question_text=question.question_text,
            options=question.options,
            correct_answer=question_data.correct_answer,
            explanation=question.explanation,
            order_index=question.order_index,
            points=question.points,
            created_at=question.created_at,
            updated_at=question.updated_at,
        )
    )


@router.patch(
    "/questions/{question_id}",
    response_model=ApiResponse[QuizQuestionWithAnswer],
)
async def update_question(
    question_id: UUID,
    question_data: QuizQuestionUpdate,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[QuizQuestionWithAnswer]:
    """Update a quiz question (instructor only)."""
    question_repo = QuizQuestionRepository(db)
    quiz_repo = QuizRepository(db)
    section_repo = SectionRepository(db)
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    question = await question_repo.get_by_id(question_id)
    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question not found",
        )

    # Check permissions
    quiz = await quiz_repo.get_by_id(question.quiz_id)
    section = await section_repo.get_by_id(quiz.section_id)
    module = await module_repo.get_by_id(section.module_id)
    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    update_data = question_data.model_dump(exclude_unset=True)

    # Handle options serialization
    if "options" in update_data and update_data["options"]:
        opts = update_data["options"]
        if hasattr(opts, "model_dump"):
            update_data["options"] = opts.model_dump()
        elif isinstance(opts, list):
            update_data["options"] = [
                opt.model_dump() if hasattr(opt, "model_dump") else opt for opt in opts
            ]

    # Handle correct_answer serialization
    if "correct_answer" in update_data and update_data["correct_answer"] is not None:
        update_data["correct_answer"] = {"value": update_data["correct_answer"]}

    if update_data:
        question = await question_repo.update(question_id, **update_data)

    correct_answer = (
        question.correct_answer.get("value", question.correct_answer)
        if isinstance(question.correct_answer, dict)
        else question.correct_answer
    )

    return ApiResponse(
        data=QuizQuestionWithAnswer(
            id=question.id,
            quiz_id=question.quiz_id,
            question_type=question.question_type,
            question_text=question.question_text,
            options=question.options,
            correct_answer=correct_answer,
            explanation=question.explanation,
            order_index=question.order_index,
            points=question.points,
            created_at=question.created_at,
            updated_at=question.updated_at,
        )
    )


@router.delete("/questions/{question_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_question(
    question_id: UUID,
    current_user: InstructorUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> None:
    """Delete a quiz question (instructor only)."""
    question_repo = QuizQuestionRepository(db)
    quiz_repo = QuizRepository(db)
    section_repo = SectionRepository(db)
    module_repo = ModuleRepository(db)
    course_repo = CourseRepository(db)

    question = await question_repo.get_by_id(question_id)
    if not question:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question not found",
        )

    # Check permissions
    quiz = await quiz_repo.get_by_id(question.quiz_id)
    section = await section_repo.get_by_id(quiz.section_id)
    module = await module_repo.get_by_id(section.module_id)
    course = await course_repo.get_by_id(module.course_id)
    if course.instructor_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    await question_repo.delete(question_id)


# ============== Quiz Attempt Endpoints ==============


@router.post("/{quiz_id}/submit", response_model=ApiResponse[QuizResultResponse])
async def submit_quiz(
    quiz_id: UUID,
    submission: QuizSubmission,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[QuizResultResponse]:
    """Submit quiz answers and get results."""
    quiz_repo = QuizRepository(db)
    attempt_repo = QuizAttemptRepository(db)
    progress_repo = SectionProgressRepository(db)

    quiz = await quiz_repo.get_with_questions(quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found",
        )

    # Build answer map
    user_answers = {str(a.question_id): a.answer for a in submission.answers}

    # Grade each question
    results: list[QuestionResult] = []
    total_points_earned = 0
    total_points_possible = 0

    for question in quiz.questions:
        question_id_str = str(question.id)
        user_answer = user_answers.get(question_id_str, None)

        # Get correct answer
        correct_answer = (
            question.correct_answer.get("value", question.correct_answer)
            if isinstance(question.correct_answer, dict)
            else question.correct_answer
        )

        # Check correctness
        is_correct = False
        if user_answer is not None:
            if question.question_type == QuestionType.MULTI_SELECT:
                # For multi-select, compare sorted lists
                user_set = set(user_answer) if isinstance(user_answer, list) else {user_answer}
                correct_set = (
                    set(correct_answer) if isinstance(correct_answer, list) else {correct_answer}
                )
                is_correct = user_set == correct_set
            else:
                # For single answer questions
                is_correct = str(user_answer).strip().lower() == str(correct_answer).strip().lower()

        points_earned = question.points if is_correct else 0
        total_points_earned += points_earned
        total_points_possible += question.points

        results.append(
            QuestionResult(
                question_id=question.id,
                correct=is_correct,
                user_answer=user_answer if user_answer is not None else "",
                correct_answer=correct_answer,
                explanation=question.explanation,
                points_earned=points_earned,
                points_possible=question.points,
            )
        )

    # Calculate score
    score = (total_points_earned / total_points_possible * 100) if total_points_possible > 0 else 0
    passed = score >= (quiz.pass_threshold * 100)

    # Create attempt record
    attempt = await attempt_repo.create_attempt(
        user_id=current_user.id,
        quiz_id=quiz_id,
        answers=user_answers,
        score=round(score, 1),
        passed=passed,
    )

    # Update section progress if passed
    if passed:
        await progress_repo.mark_quiz_passed(current_user.id, quiz.section_id)

    return ApiResponse(
        data=QuizResultResponse(
            id=attempt.id,
            quiz_id=attempt.quiz_id,
            user_id=attempt.user_id,
            score=attempt.score,
            passed=attempt.passed,
            completed_at=attempt.completed_at,
            created_at=attempt.created_at,
            results=results,
            total_points_earned=total_points_earned,
            total_points_possible=total_points_possible,
            pass_threshold=quiz.pass_threshold,
        )
    )


@router.get("/{quiz_id}/attempts", response_model=ApiResponse[list[QuizAttemptHistory]])
async def get_quiz_attempts(
    quiz_id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=50),
) -> ApiResponse[list[QuizAttemptHistory]]:
    """Get the current user's attempts for a quiz."""
    quiz_repo = QuizRepository(db)
    attempt_repo = QuizAttemptRepository(db)

    quiz = await quiz_repo.get_by_id(quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found",
        )

    attempts = await attempt_repo.get_user_attempts(
        current_user.id, quiz_id, skip=skip, limit=limit
    )

    return ApiResponse(
        data=[
            QuizAttemptHistory(
                id=a.id,
                score=a.score,
                passed=a.passed,
                completed_at=a.completed_at,
            )
            for a in attempts
        ]
    )


@router.get("/{quiz_id}/attempts/{attempt_id}", response_model=ApiResponse[QuizResultResponse])
async def get_attempt_details(
    quiz_id: UUID,
    attempt_id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[QuizResultResponse]:
    """Get detailed results for a specific attempt."""
    quiz_repo = QuizRepository(db)
    attempt_repo = QuizAttemptRepository(db)

    quiz = await quiz_repo.get_with_questions(quiz_id)
    if not quiz:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Quiz not found",
        )

    attempt = await attempt_repo.get_by_id(attempt_id)
    if not attempt or attempt.quiz_id != quiz_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Attempt not found",
        )

    # Only allow viewing own attempts
    if attempt.user_id != current_user.id and current_user.role not in [
        UserRole.INSTRUCTOR,
        UserRole.ADMIN,
    ]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied",
        )

    # Reconstruct results from stored answers
    user_answers = attempt.answers
    results: list[QuestionResult] = []
    total_points_earned = 0
    total_points_possible = 0

    for question in quiz.questions:
        question_id_str = str(question.id)
        user_answer = user_answers.get(question_id_str, None)

        correct_answer = (
            question.correct_answer.get("value", question.correct_answer)
            if isinstance(question.correct_answer, dict)
            else question.correct_answer
        )

        is_correct = False
        if user_answer is not None:
            if question.question_type == QuestionType.MULTI_SELECT:
                user_set = set(user_answer) if isinstance(user_answer, list) else {user_answer}
                correct_set = (
                    set(correct_answer) if isinstance(correct_answer, list) else {correct_answer}
                )
                is_correct = user_set == correct_set
            else:
                is_correct = str(user_answer).strip().lower() == str(correct_answer).strip().lower()

        points_earned = question.points if is_correct else 0
        total_points_earned += points_earned
        total_points_possible += question.points

        results.append(
            QuestionResult(
                question_id=question.id,
                correct=is_correct,
                user_answer=user_answer if user_answer is not None else "",
                correct_answer=correct_answer,
                explanation=question.explanation,
                points_earned=points_earned,
                points_possible=question.points,
            )
        )

    return ApiResponse(
        data=QuizResultResponse(
            id=attempt.id,
            quiz_id=attempt.quiz_id,
            user_id=attempt.user_id,
            score=attempt.score,
            passed=attempt.passed,
            completed_at=attempt.completed_at,
            created_at=attempt.created_at,
            results=results,
            total_points_earned=total_points_earned,
            total_points_possible=total_points_possible,
            pass_threshold=quiz.pass_threshold,
        )
    )


# ============== Section Quiz Status Endpoint ==============


@router.get("/section/{section_id}/status", response_model=ApiResponse[SectionQuizStatus])
async def get_section_quiz_status(
    section_id: UUID,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[SectionQuizStatus]:
    """Get the quiz status for a section."""
    section_repo = SectionRepository(db)
    quiz_repo = QuizRepository(db)
    attempt_repo = QuizAttemptRepository(db)
    progress_repo = SectionProgressRepository(db)

    section = await section_repo.get_by_id(section_id)
    if not section or section.deleted_at:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Section not found",
        )

    quiz = await quiz_repo.get_by_section(section_id)

    if not quiz:
        return ApiResponse(
            data=SectionQuizStatus(
                section_id=section_id,
                has_quiz=False,
                quiz_id=None,
                quiz_passed=False,
                best_score=None,
                attempt_count=0,
                can_proceed=True,
            )
        )

    # Get attempt info
    best_attempt = await attempt_repo.get_best_attempt(current_user.id, quiz.id)
    attempt_count = await attempt_repo.get_attempt_count(current_user.id, quiz.id)

    # Check if passed
    progress = await progress_repo.get_by_user_and_section(current_user.id, section_id)
    quiz_passed = progress.quiz_passed if progress else False

    return ApiResponse(
        data=SectionQuizStatus(
            section_id=section_id,
            has_quiz=True,
            quiz_id=quiz.id,
            quiz_passed=quiz_passed,
            best_score=best_attempt.score if best_attempt else None,
            attempt_count=attempt_count,
            can_proceed=quiz_passed,
        )
    )
