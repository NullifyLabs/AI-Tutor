"""Code execution API endpoints."""

import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.middleware.auth import CurrentUser
from app.models.execution import ExecutionType
from app.repositories.execution import ExecutionLogRepository
from app.schemas.common import ApiResponse
from app.schemas.execution import (
    CodeExecutionRequest,
    CodeExecutionResponse,
    ExecutionLogList,
    ExecutionLogResponse,
    ExecutionStatus,
    Judge0Status,
    LanguageInfo,
)
from app.services.judge0 import Judge0Error, Judge0Service, LANGUAGE_IDS, LANGUAGE_NAMES

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/languages", response_model=ApiResponse[list[LanguageInfo]])
async def get_supported_languages() -> ApiResponse[list[LanguageInfo]]:
    """Get list of supported programming languages."""
    # Deduplicate languages (python and python3 map to same ID)
    seen_ids = set()
    languages = []
    for key, lang_id in LANGUAGE_IDS.items():
        if lang_id not in seen_ids:
            seen_ids.add(lang_id)
            name = LANGUAGE_NAMES.get(lang_id, key)
            # Parse name and version
            if "(" in name:
                lang_name, version = name.split("(", 1)
                version = version.rstrip(")")
            else:
                parts = name.split(" ", 1)
                lang_name = parts[0]
                version = parts[1] if len(parts) > 1 else None

            languages.append(
                LanguageInfo(
                    id=lang_id,
                    name=lang_name.strip(),
                    version=version.strip() if version else None,
                    is_compiled=key in ["c", "cpp", "java", "csharp", "go", "rust"],
                )
            )

    return ApiResponse(data=languages)


@router.post("/run", response_model=ApiResponse[CodeExecutionResponse])
async def run_code(
    request: CodeExecutionRequest,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
) -> ApiResponse[CodeExecutionResponse]:
    """
    Execute code and return results.

    This is for practice runs - unlimited retries allowed.
    """
    judge0 = Judge0Service()
    log_repo = ExecutionLogRepository(db)

    # Validate code size
    code_size = len(request.code.encode("utf-8"))
    if code_size > 65536:  # 64KB
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Code exceeds maximum size of 64KB",
        )

    try:
        # Execute code
        result = await judge0.execute_code(
            code=request.code,
            language=request.language,
            stdin=request.stdin,
            wait=True,
        )

        # Log the execution
        await log_repo.create_log(
            user_id=current_user.id,
            execution_type=ExecutionType.PRACTICE,
            language=request.language,
            code_hash=judge0.hash_code(request.code),
            code_size=code_size,
            judge0_token=result.get("token"),
            judge0_status_id=result.get("status_id"),
            judge0_status=result.get("status"),
            time_seconds=result.get("time"),
            memory_kb=result.get("memory"),
            stdout=result.get("stdout"),
            stderr=result.get("stderr"),
            compile_output=result.get("compile_output"),
            raw_response=result,
        )

        return ApiResponse(
            data=CodeExecutionResponse(
                token=result.get("token", ""),
                status=result.get("status", "Unknown"),
                status_id=result.get("status_id", 0),
                stdout=result.get("stdout"),
                stderr=result.get("stderr"),
                compile_output=result.get("compile_output"),
                message=result.get("message"),
                time=result.get("time"),
                memory=result.get("memory"),
                exit_code=result.get("exit_code"),
            )
        )

    except Judge0Error as e:
        logger.error(f"Code execution failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )


@router.post("/submit", response_model=ApiResponse[dict])
async def submit_code_async(
    request: CodeExecutionRequest,
    current_user: CurrentUser,
) -> ApiResponse[dict]:
    """
    Submit code for asynchronous execution.

    Returns a token that can be used to check status.
    """
    judge0 = Judge0Service()

    # Validate code size
    code_size = len(request.code.encode("utf-8"))
    if code_size > 65536:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Code exceeds maximum size of 64KB",
        )

    try:
        result = await judge0.execute_code(
            code=request.code,
            language=request.language,
            stdin=request.stdin,
            wait=False,
        )

        return ApiResponse(
            data={
                "token": result.get("token"),
                "status": "submitted",
                "message": "Code submitted for execution. Use GET /status/{token} to check results.",
            }
        )

    except Judge0Error as e:
        logger.error(f"Code submission failed: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )


@router.get("/status/{token}", response_model=ApiResponse[ExecutionStatus])
async def get_execution_status(
    token: str,
    current_user: CurrentUser,
) -> ApiResponse[ExecutionStatus]:
    """Get the status of a code execution by token."""
    judge0 = Judge0Service()

    try:
        result = await judge0.get_submission(token)
        status_info = result.get("status", {})
        status_id = status_info.get("id", 0)

        return ApiResponse(
            data=ExecutionStatus(
                token=token,
                status=status_info.get("description", "Unknown"),
                status_id=status_id,
                finished=Judge0Status.is_finished(status_id),
            )
        )

    except Judge0Error as e:
        logger.error(f"Failed to get execution status: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )


@router.get("/result/{token}", response_model=ApiResponse[CodeExecutionResponse])
async def get_execution_result(
    token: str,
    current_user: CurrentUser,
) -> ApiResponse[CodeExecutionResponse]:
    """Get the full result of a code execution by token."""
    judge0 = Judge0Service()

    try:
        result = await judge0.get_submission(token)
        status_info = result.get("status", {})

        return ApiResponse(
            data=CodeExecutionResponse(
                token=token,
                status=status_info.get("description", "Unknown"),
                status_id=status_info.get("id", 0),
                stdout=result.get("stdout"),
                stderr=result.get("stderr"),
                compile_output=result.get("compile_output"),
                message=result.get("message"),
                time=float(result.get("time", 0)) if result.get("time") else None,
                memory=result.get("memory"),
                exit_code=result.get("exit_code"),
            )
        )

    except Judge0Error as e:
        logger.error(f"Failed to get execution result: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        )


@router.get("/history", response_model=ApiResponse[ExecutionLogList])
async def get_execution_history(
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)],
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
) -> ApiResponse[ExecutionLogList]:
    """Get the current user's execution history."""
    log_repo = ExecutionLogRepository(db)

    logs = await log_repo.get_user_executions(
        current_user.id,
        execution_type=ExecutionType.PRACTICE,
        skip=skip,
        limit=limit,
    )

    total = await log_repo.count(filters={"user_id": current_user.id})

    return ApiResponse(
        data=ExecutionLogList(
            logs=[ExecutionLogResponse.model_validate(log) for log in logs],
            total=total,
        )
    )


@router.get("/health", response_model=ApiResponse[dict])
async def check_judge0_health() -> ApiResponse[dict]:
    """Check if Judge0 service is available."""
    judge0 = Judge0Service()
    is_healthy = await judge0.health_check()

    if not is_healthy:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Code execution service is unavailable",
        )

    return ApiResponse(data={"status": "healthy", "service": "judge0"})
