from datetime import datetime
from uuid import UUID

from pydantic import Field, field_validator

from app.enum.item_status import ItemStatus
from app.schemas.audit import HistoricalRecord
from app.schemas.base import SchemaAudit, SchemaBase, SchemaId
from app.validations.item import ItemValidation


class ItemCreateRequest(SchemaBase):
    name: str = Field(
        min_length=ItemValidation.NAME_MIN_LENGTH,
        max_length=ItemValidation.NAME_MAX_LENGTH,
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return ItemValidation.validate_name(value)


class ItemUpdateRequest(ItemCreateRequest):
    version_id: int = Field(ge=1)


class ItemTransitionRequest(SchemaBase):
    version_id: int = Field(ge=1)


class ItemResponse(ItemCreateRequest, SchemaId):
    status: ItemStatus


class ItemResponseAudit(ItemResponse, SchemaAudit):
    pass


class ItemHistory(HistoricalRecord):
    item_id: UUID
    name: str | None
    status: ItemStatus | None
    deleted_at: datetime | None
    version: int | None
