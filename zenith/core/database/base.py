"""Declarative base, reusable column mixins and the money column type.

Money is stored through a portable :class:`Money` type decorator that keeps
values as :class:`decimal.Decimal` in Python at all times. Floating-point
arithmetic is never used for financial amounts (see the project requirements).
On SQLite the value is persisted as a fixed-point string to avoid SQLite's
``REAL`` affinity silently turning money into a float; on PostgreSQL / SQL
Server the native ``NUMERIC`` type is used, so a future server migration keeps
proper numeric columns.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import Boolean, DateTime, Numeric, String, TypeDecorator
from sqlalchemy.orm import DeclarativeBase, Mapped, declared_attr, mapped_column

MONEY_QUANT = Decimal("0.0001")


def money(value: object) -> Decimal:
    """Coerce ``value`` to a quantised :class:`Decimal` money amount.

    Accepts ``Decimal``, ``int``, ``str`` (never ``float`` directly, but a float
    is tolerated via ``str`` conversion for convenience in tests).
    """
    if value is None:
        return Decimal("0").quantize(MONEY_QUANT)
    if isinstance(value, Decimal):
        dec = value
    else:
        dec = Decimal(str(value))
    return dec.quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)


class Money(TypeDecorator):
    """Decimal money type that is safe on SQLite and native on real servers."""

    impl = Numeric(18, 4)
    cache_ok = True

    def load_dialect_impl(self, dialect):  # noqa: ANN001, D401
        if dialect.name == "sqlite":
            return dialect.type_descriptor(String(40))
        return dialect.type_descriptor(Numeric(18, 4, asdecimal=True))

    def process_bind_param(self, value, dialect):  # noqa: ANN001
        if value is None:
            return None
        dec = money(value)
        if dialect.name == "sqlite":
            return format(dec, "f")
        return dec

    def process_result_value(self, value, dialect):  # noqa: ANN001
        if value is None:
            return None
        return money(value)


class Base(DeclarativeBase):
    """Common declarative base for all ORM models."""


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class TimestampMixin:
    """Adds created/updated audit timestamps (stored UTC-naive, ISO in DB)."""

    @declared_attr
    def created_at(cls) -> Mapped[datetime]:  # noqa: N805
        return mapped_column(DateTime, default=_utcnow, nullable=False)

    @declared_attr
    def updated_at(cls) -> Mapped[datetime]:  # noqa: N805
        return mapped_column(
            DateTime, default=_utcnow, onupdate=_utcnow, nullable=False
        )


class SoftDeleteMixin:
    """Adds soft-delete columns so records are hidden, not physically removed."""

    @declared_attr
    def is_deleted(cls) -> Mapped[bool]:  # noqa: N805
        return mapped_column(Boolean, default=False, nullable=False, index=True)

    @declared_attr
    def deleted_at(cls) -> Mapped[datetime | None]:  # noqa: N805
        return mapped_column(DateTime, nullable=True)

    def soft_delete(self) -> None:
        self.is_deleted = True
        self.deleted_at = _utcnow()
