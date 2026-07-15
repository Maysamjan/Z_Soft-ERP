"""Shared building blocks for the service/repository layer."""

from __future__ import annotations

from typing import Generic, Iterable, Sequence, Type, TypeVar

from sqlalchemy import select
from sqlalchemy.orm import Session

from zenith.core.database.base import Base
from zenith.core.errors import NotFoundError

TModel = TypeVar("TModel", bound=Base)


class BaseRepository(Generic[TModel]):
    """Thin data-access wrapper around a SQLAlchemy session.

    Repositories never open transactions themselves; the calling service owns
    the unit of work. This keeps the layering ``service -> repository ->
    session`` clean and testable.
    """

    model: Type[TModel]

    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, entity_id: int) -> TModel | None:
        return self.session.get(self.model, entity_id)

    def get_or_404(self, entity_id: int) -> TModel:
        obj = self.get(entity_id)
        if obj is None:
            raise NotFoundError(f"{self.model.__name__} {entity_id} not found.")
        return obj

    def add(self, obj: TModel) -> TModel:
        self.session.add(obj)
        self.session.flush()  # assign PK without committing
        return obj

    def list(self, *criteria, order_by=None) -> Sequence[TModel]:
        stmt = select(self.model)
        if criteria:
            stmt = stmt.where(*criteria)
        # Respect soft-delete when the model supports it.
        if hasattr(self.model, "is_deleted"):
            stmt = stmt.where(self.model.is_deleted.is_(False))
        if order_by is not None:
            stmt = stmt.order_by(order_by)
        return self.session.execute(stmt).scalars().all()

    def find(self, *criteria) -> TModel | None:
        stmt = select(self.model).where(*criteria)
        return self.session.execute(stmt).scalars().first()


def next_number(session: Session, model: Type[Base], prefix: str, width: int = 6) -> str:
    """Generate the next human document/payment number for ``model``.

    Uses a per-prefix count. Adequate for the single-writer desktop use case;
    a server deployment would swap this for a dedicated sequence table.
    """
    count = session.query(model).count()
    return f"{prefix}-{count + 1:0{width}d}"
