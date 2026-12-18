from typing import Literal

from pydantic import Field

from app.enum.item_status import ItemStatus
from app.schemas.listing import ListQuery


class ItemListQuery(ListQuery):
    sort_by: Literal["id", "created_at", "updated_at", "name", "status"] = "created_at"
    name: str | None = Field(default=None, min_length=1, max_length=255)
    status: ItemStatus | None = None
