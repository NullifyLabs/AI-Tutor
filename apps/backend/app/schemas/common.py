"""Common schema definitions for API responses."""

from typing import Generic, TypeVar

from pydantic import BaseModel, Field

DataT = TypeVar("DataT")


class ApiError(BaseModel):
    """RFC 7807 Problem Details format for errors."""

    type: str = Field(description="A URI reference identifying the problem type")
    title: str = Field(description="A short, human-readable summary")
    status: int = Field(description="HTTP status code")
    detail: str = Field(description="A human-readable explanation")
    instance: str | None = Field(default=None, description="A URI reference to the specific occurrence")


class PaginationMeta(BaseModel):
    """Pagination metadata for list responses."""

    cursor: str | None = Field(default=None, description="Cursor for the next page")
    has_more: bool = Field(default=False, description="Whether there are more results")
    total: int | None = Field(default=None, description="Total count (if available)")


class ApiResponse(BaseModel, Generic[DataT]):
    """Standard API response envelope."""

    data: DataT | None = None
    error: ApiError | None = None
    meta: dict | None = None


class PaginatedResponse(BaseModel, Generic[DataT]):
    """Paginated API response envelope."""

    data: list[DataT]
    error: ApiError | None = None
    meta: PaginationMeta
