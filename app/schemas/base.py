from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.validations.user import UserValidation


class SchemaBase(BaseModel):
    """Base schema for all application schemas."""

    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
        validate_assignment=True,
    )


class SchemaId(SchemaBase):
    """Schema containing entity identification."""

    id: UUID
    version_id: int = Field(
        ge=1,
        description="Optimistic locking version",
        examples=[1],
    )


class SchemaAudit(SchemaId):
    """Schema containing entity identification and audit fields."""

    created_at: datetime
    updated_at: datetime
    deleted_at: datetime | None = None
    created_by: UUID | None = None
    updated_by: UUID | None = None
    deleted_by: UUID | None = None


class DTOPagination(SchemaBase):
    """Schema for paginated responses."""

    total: int = Field(ge=0, description="Total number of items")
    page: int = Field(default=1, ge=1, description="Current page")
    limit: int = Field(default=20, ge=1, le=100, description="Items per page")
    total_pages: int = Field(ge=0, description="Total number of pages")
    has_next: bool = Field(description="Whether there is a next page")
    has_prev: bool = Field(description="Whether there is a previous page")


class PaginatedResponse[T](DTOPagination):
    """Generic schema for paginated list responses."""

    items: list[T] = Field(description="List of items for the current page")


class FieldError(SchemaBase):
    """Schema for individual validation errors."""

    field: str
    rejected_value: Any | None = None
    message: str


class ResponseError(SchemaBase):
    """Standard schema for API error responses."""

    code: int
    status: str
    message: str
    error_code: str | None = None
    validation_errors: list[FieldError] | None = None


class SchemaSwagger(SchemaBase):
    """Schema for Swagger authentication examples."""

    username: str = Field(
        min_length=UserValidation.USERNAME_MIN_LENGTH, max_length=UserValidation.USERNAME_MAX_LENGTH
    )
    password: str = Field(
        min_length=UserValidation.PASSWORD_MIN_LENGTH, max_length=UserValidation.PASSWORD_MAX_LENGTH
    )
