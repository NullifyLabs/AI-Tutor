"""Execution log repository."""

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.execution import ExecutionLog, ExecutionType
from app.repositories.base import BaseRepository


class ExecutionLogRepository(BaseRepository[ExecutionLog]):
    """Repository for ExecutionLog model."""

    def __init__(self, session: AsyncSession):
        super().__init__(ExecutionLog, session)

    async def get_user_executions(
        self,
        user_id: UUID,
        *,
        execution_type: ExecutionType | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[ExecutionLog]:
        """Get execution logs for a user."""
        query = select(ExecutionLog).where(ExecutionLog.user_id == user_id)

        if execution_type:
            query = query.where(ExecutionLog.execution_type == execution_type)

        query = query.order_by(ExecutionLog.created_at.desc()).offset(skip).limit(limit)
        result = await self.session.execute(query)
        return list(result.scalars().all())

    async def create_log(
        self,
        user_id: UUID,
        execution_type: ExecutionType,
        language: str,
        code_hash: str,
        code_size: int,
        judge0_token: str | None = None,
        judge0_status_id: int | None = None,
        judge0_status: str | None = None,
        time_seconds: float | None = None,
        memory_kb: int | None = None,
        stdout: str | None = None,
        stderr: str | None = None,
        compile_output: str | None = None,
        raw_response: dict | None = None,
        submission_id: UUID | None = None,
    ) -> ExecutionLog:
        """Create an execution log entry."""
        log = ExecutionLog(
            user_id=user_id,
            execution_type=execution_type,
            language=language,
            code_hash=code_hash,
            code_size=code_size,
            judge0_token=judge0_token,
            judge0_status_id=judge0_status_id,
            judge0_status=judge0_status,
            time_seconds=time_seconds,
            memory_kb=memory_kb,
            stdout=self._truncate(stdout, 10000),  # 10KB limit
            stderr=self._truncate(stderr, 10000),
            compile_output=self._truncate(compile_output, 10000),
            raw_response=raw_response,
            submission_id=submission_id,
        )
        self.session.add(log)
        await self.session.flush()
        await self.session.refresh(log)
        return log

    @staticmethod
    def _truncate(text: str | None, max_length: int) -> str | None:
        """Truncate text to max length."""
        if text is None:
            return None
        if len(text) <= max_length:
            return text
        return text[:max_length - 3] + "..."
