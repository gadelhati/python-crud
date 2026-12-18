from uuid import UUID

from sqlalchemy.orm import Session

from app.enum.item_status import ItemStatus
from app.models.item import Item
from app.repositories.item import ItemRepository
from app.schemas.item import ItemCreateRequest, ItemResponse, ItemUpdateRequest
from app.services.base import ServiceBase, ServiceError


class ServiceItem(ServiceBase[Item, ItemCreateRequest, ItemUpdateRequest, ItemResponse]):
    def __init__(self, db: Session) -> None:
        self.items = ItemRepository(db)
        super().__init__(db, self.items, ItemResponse)

    def update(
        self,
        id: UUID,
        dto: ItemUpdateRequest,
        current_user_id: UUID | None = None,
    ) -> ItemResponse:
        item = self._get_or_404(id)
        self._check_expected_version(item, dto.version_id)
        if item.status == ItemStatus.REVIEWED:
            raise ServiceError("Reviewed items are immutable", code="invalid_operation")

        item.name = dto.name
        if item.status != ItemStatus.DRAFT:
            item.status = ItemStatus.DRAFT
        self._stamp(item, current_user_id)
        self._execute_database_operation("update", lambda: self.items.save(item))
        return self._to_dto(item)

    def transition(
        self,
        id: UUID,
        target_status: ItemStatus,
        expected_version: int,
        current_user_id: UUID,
    ) -> ItemResponse:
        item = self._get_or_404(id)
        self._check_expected_version(item, expected_version)
        valid_transitions = {
            ItemStatus.DRAFT: ItemStatus.DONE,
            ItemStatus.DONE: ItemStatus.VERIFIED,
            ItemStatus.VERIFIED: ItemStatus.REVIEWED,
        }
        if valid_transitions.get(item.status) != target_status:
            raise ServiceError(
                f"Cannot transition item from '{item.status.value}' to '{target_status.value}'",
                code="invalid_operation",
            )

        item.status = target_status
        self._stamp(item, current_user_id)
        self._execute_database_operation(
            target_status.value,
            lambda: self.items.save(item),
        )
        return self._to_dto(item)
