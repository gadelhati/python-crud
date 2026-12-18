from app.models.item import Item
from app.repositories.base import SoftDeleteRepository


class ItemRepository(SoftDeleteRepository[Item]):
    model = Item
    filter_fields = {"name": Item.name, "status": Item.status}
    text_filter_fields = frozenset({"name"})
    sort_fields = {"name": Item.name, "status": Item.status}
