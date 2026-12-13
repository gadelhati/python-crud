"""Generic service layer for CRUD operations with audit and DTO conversion."""

from collections.abc import Callable, Sequence
from math import ceil
from typing import Any
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.models.base import EntityBase
from app.repositories.base import SoftDeleteRepository
from app.schemas.base import DTOPagination
from app.schemas.listing import ListQuery
from app.services.database_errors import execute_database_operation
from app.services.errors import ServiceError


class ServiceBase[
    M: EntityBase,
    C: BaseModel,
    U: BaseModel,
    R: BaseModel,
]:
    """Generic CRUD orchestration: rules, audit, transaction and DTO conversion."""

    def __init__(
        self,
        db: Session,
        repository: SoftDeleteRepository[M],
        response_schema: type[R],
    ) -> None:
        self.db = db
        self.repository = repository
        self.response_schema = response_schema

    # ---- helpers ----------------------------------------------------------

    def _name(self) -> str:
        return self.repository.model.__name__

    def _execute_database_operation[T](
        self,
        operation: str,
        callback: Callable[[], T],
    ) -> T:
        """Execute a database operation with centralized error handling."""
        return execute_database_operation(
            self.db,
            self._name(),
            operation,
            callback,
        )

    def _to_dto(self, entity: M) -> R:
        return self.response_schema.model_validate(entity, from_attributes=True)

    def _get_or_404(
        self,
        id: UUID,
        *,
        include_deleted: bool = False,
    ) -> M:
        entity = self._execute_database_operation(
            "get",
            lambda: self.repository.find_by_id(
                id,
                include_deleted=include_deleted,
            ),
        )

        if entity is None:
            raise ServiceError(
                f"{self._name()} with id {id} not found",
                code="not_found",
            )

        return entity

    @staticmethod
    def _stamp(
        entity: EntityBase,
        user_id: UUID | None,
        *,
        created: bool = False,
    ) -> None:
        """Fills audit fields on the entity."""
        if user_id is not None and not isinstance(user_id, UUID):
            raise TypeError(
                f"Expected UUID or None for audit user_id, got {type(user_id).__name__}"
            )

        if created:
            entity.created_by = user_id
        else:
            entity.updated_by = user_id

    @staticmethod
    def _validate_ids(
        ids: Sequence[UUID],
        max_items: int,
        label: str,
    ) -> None:
        if len(ids) > max_items:
            raise ServiceError(
                f"Cannot have more than {max_items} {label}",
                code="validation_error",
            )

        if len(ids) != len(set(ids)):
            raise ServiceError(
                f"Duplicate {label} are not allowed",
                code="validation_error",
            )

    @staticmethod
    def _check_found(
        found: Sequence[EntityBase],
        ids: Sequence[UUID],
        label: str,
    ) -> None:
        missing = set(ids) - {entity.id for entity in found}

        if missing:
            raise ServiceError(
                f"Some {label} not found: {', '.join(sorted(map(str, missing)))}",
                code=f"{label}_not_found",
            )

    # ---- CRUD -------------------------------------------------------------

    def get(
        self,
        id: UUID,
        include_deleted: bool = False,
    ) -> R:
        return self._to_dto(self._get_or_404(id, include_deleted=include_deleted))

    @staticmethod
    def _page[T](
        items: list[T],
        total: int,
        page: int,
        limit: int,
    ) -> dict[str, Any]:
        """Builds the flat shape expected by PaginatedResponse."""
        total_pages = ceil(total / limit) if limit else 1

        pagination = DTOPagination(
            total=total,
            page=page,
            limit=limit,
            total_pages=total_pages,
            has_next=page < total_pages,
            has_prev=page > 1 and total > 0,
        )

        return {"items": items, **pagination.model_dump()}

    def list(
        self,
        page: int = 1,
        limit: int = 20,
        include_deleted: bool = False,
        query_options: ListQuery | None = None,
    ) -> dict[str, Any]:
        options = query_options or ListQuery(page=page, limit=limit)
        filters = options.filters()

        def query() -> tuple[int, list[M]]:
            total = self.repository.count(
                include_deleted=include_deleted,
                filters=filters,
            )
            rows = self.repository.find_all(
                offset=(options.page - 1) * options.limit,
                limit=options.limit,
                include_deleted=include_deleted,
                filters=filters,
                sort_by=options.sort_by,
                sort_order=options.sort_order,
            )
            return total, rows

        total, rows = self._execute_database_operation("list", query)

        return self._page(
            [self._to_dto(row) for row in rows],
            total,
            options.page,
            options.limit,
        )

    def create(
        self,
        dto: C,
        current_user_id: UUID | None = None,
    ) -> R:
        entity = self.repository.model(**dto.model_dump(exclude_unset=True))
        self._stamp(entity, current_user_id, created=True)

        self._execute_database_operation(
            "create",
            lambda: self.repository.save(entity),
        )

        return self._to_dto(entity)

    def update(
        self,
        id: UUID,
        dto: U,
        current_user_id: UUID | None = None,
    ) -> R:
        entity = self._get_or_404(id)

        for field, value in dto.model_dump(exclude_unset=True).items():
            setattr(entity, field, value)

        self._stamp(entity, current_user_id)

        self._execute_database_operation(
            "update",
            lambda: self.repository.save(entity),
        )

        return self._to_dto(entity)

    def delete(self, id: UUID) -> bool:
        """Hard delete. Transaction commit handled by get_db."""
        deleted = self._execute_database_operation(
            "delete",
            lambda: self.repository.delete_by_id(id),
        )

        if not deleted:
            raise ServiceError(
                f"{self._name()} with id {id} not found",
                code="not_found",
            )

        return True

    def soft_delete(
        self,
        id: UUID,
        current_user_id: UUID | None = None,
    ) -> bool:
        """Soft delete. Transaction commit handled by get_db."""
        deleted = self._execute_database_operation(
            "soft_delete",
            lambda: self.repository.soft_delete_by_id(id, current_user_id),
        )

        if not deleted:
            raise ServiceError(
                f"{self._name()} with id {id} not found",
                code="not_found",
            )

        return True

    def restore(
        self,
        id: UUID,
        current_user_id: UUID | None = None,
    ) -> R:
        entity = self._execute_database_operation(
            "restore",
            lambda: self.repository.restore_by_id(
                id,
                restored_by=current_user_id,
            ),
        )

        if entity is None:
            raise ServiceError(
                f"{self._name()} with id {id} not found or not deleted",
                code="invalid_operation",
            )

        self._execute_database_operation(
            "restore",
            lambda: self.repository.save(entity),
        )

        return self._to_dto(entity)

    # ---- Audit ------------------------------------------------------------

    def get_audit[A: BaseModel](
        self,
        id: UUID,
        audit_schema: type[A],
        include_deleted: bool = True,
    ) -> A:
        entity = self._get_or_404(
            id,
            include_deleted=include_deleted,
        )
        return audit_schema.model_validate(entity, from_attributes=True)

    def list_audit[A: BaseModel](
        self,
        audit_schema: type[A],
        page: int = 1,
        limit: int = 20,
        include_deleted: bool = True,
    ) -> dict[str, Any]:
        """List all entities with their audit fields."""

        def query() -> tuple[Sequence[M], int]:
            total = self.repository.count(include_deleted=include_deleted)
            rows = self.repository.find_all(
                offset=(page - 1) * limit,
                limit=limit,
                include_deleted=include_deleted,
            )
            return rows, total

        rows, total = self._execute_database_operation(
            "list_audit",
            query,
        )

        items = [audit_schema.model_validate(row, from_attributes=True) for row in rows]

        return self._page(items, total, page, limit)

    # ---- Optimistic locking -----------------------------------------------

    def _check_expected_version(
        self,
        entity: M,
        expected_version: int,
    ) -> None:
        """Reject updates based on an outdated entity version."""
        if entity.version_id != expected_version:
            raise ServiceError(
                f"{self._name()} was modified by another request. "
                "Retrieve the resource again before updating.",
                code="conflict",
            )
