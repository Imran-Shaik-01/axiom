from typing import Any, Generic, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: list[Any] | None = None


class ApiResponse(BaseModel, Generic[T]):
    """Every endpoint returns this envelope."""

    success: bool = True
    data: T | None = None
    error: ErrorDetail | None = None
