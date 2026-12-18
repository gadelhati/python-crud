from sqlalchemy import Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.enum.item_status import ItemStatus
from app.models.base import EntityBase


class Item(EntityBase):
    """Item tracked through the custody workflow."""

    __tablename__ = "items"

    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    status: Mapped[ItemStatus] = mapped_column(
        Enum(
            ItemStatus,
            name="enum_item_status",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda statuses: [status.value for status in statuses],
        ),
        default=ItemStatus.DRAFT,
        server_default=ItemStatus.DRAFT.value,
        nullable=False,
    )
