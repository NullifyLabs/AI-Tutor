"""Code execution schemas."""

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field

from app.models.execution import ExecutionType


# Language configuration
class LanguageInfo(BaseModel):
    """Information about a supported programming language."""

    id: int  # Judge0 language ID
    name: str
    version: str | None = None
    is_compiled: bool = False


# Code execution request/response
class CodeExecutionRequest(BaseModel):
    """Schema for requesting code execution."""

    code: str = Field(min_length=1, max_length=65536)  # 64KB limit
    language: str = "python"
    stdin: str | None = None


class CodeExecutionResponse(BaseModel):
    """Schema for code execution response."""

    token: str
    status: str
    status_id: int
    stdout: str | None
    stderr: str | None
    compile_output: str | None
    message: str | None
    time: float | None  # seconds
    memory: int | None  # KB
    exit_code: int | None


class ExecutionStatus(BaseModel):
    """Schema for execution status check."""

    token: str
    status: str
    status_id: int
    finished: bool


# Execution log schemas
class ExecutionLogResponse(BaseModel):
    """Schema for execution log response."""

    id: UUID
    execution_type: ExecutionType
    language: str
    judge0_status: str | None
    time_seconds: float | None
    memory_kb: int | None
    stdout: str | None
    stderr: str | None
    compile_output: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class ExecutionLogList(BaseModel):
    """Schema for listing execution logs."""

    logs: list[ExecutionLogResponse]
    total: int


# Judge0 status codes
class Judge0Status:
    """Judge0 status codes for reference."""

    IN_QUEUE = 1
    PROCESSING = 2
    ACCEPTED = 3  # Success
    WRONG_ANSWER = 4
    TIME_LIMIT_EXCEEDED = 5
    COMPILATION_ERROR = 6
    RUNTIME_ERROR_SIGSEGV = 7
    RUNTIME_ERROR_SIGXFSZ = 8
    RUNTIME_ERROR_SIGFPE = 9
    RUNTIME_ERROR_SIGABRT = 10
    RUNTIME_ERROR_NZEC = 11
    RUNTIME_ERROR_OTHER = 12
    INTERNAL_ERROR = 13
    EXEC_FORMAT_ERROR = 14

    FINISHED_STATUSES = {3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14}

    STATUS_NAMES = {
        1: "In Queue",
        2: "Processing",
        3: "Accepted",
        4: "Wrong Answer",
        5: "Time Limit Exceeded",
        6: "Compilation Error",
        7: "Runtime Error (SIGSEGV)",
        8: "Runtime Error (SIGXFSZ)",
        9: "Runtime Error (SIGFPE)",
        10: "Runtime Error (SIGABRT)",
        11: "Runtime Error (NZEC)",
        12: "Runtime Error (Other)",
        13: "Internal Error",
        14: "Exec Format Error",
    }

    @classmethod
    def is_finished(cls, status_id: int) -> bool:
        """Check if execution is finished."""
        return status_id in cls.FINISHED_STATUSES

    @classmethod
    def get_name(cls, status_id: int) -> str:
        """Get human-readable status name."""
        return cls.STATUS_NAMES.get(status_id, "Unknown")

    @classmethod
    def is_success(cls, status_id: int) -> bool:
        """Check if execution was successful."""
        return status_id == cls.ACCEPTED

    @classmethod
    def is_error(cls, status_id: int) -> bool:
        """Check if execution had an error."""
        return status_id >= 4
