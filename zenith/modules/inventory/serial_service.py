"""Serialized-unit (IMEI / serial number) tracking service.

Powers the mobile, computer and electronics profiles: each physical device is
tracked individually, with duplicate IMEI/serial prevented at the database
level. Selling a device flips its status; returning it restores it.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from zenith.core.audit import AuditService
from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.database.base import money
from zenith.core.errors import NotFoundError, ValidationError
from zenith.core.models.serialization import SerialUnit


class SerialTrackingService:
    def __init__(self, audit: AuditService | None = None) -> None:
        self._audit = audit or AuditService()

    def register_unit(
        self,
        session: Session,
        ctx: SecurityContext,
        *,
        item_id: int,
        imei1: str | None = None,
        imei2: str | None = None,
        serial_number: str | None = None,
        condition: str = "new",
        cost_price: Decimal | int | str = 0,
        sale_price: Decimal | int | str = 0,
        warehouse_id: int | None = None,
        warranty_until: date | None = None,
        purchase_document_id: int | None = None,
    ) -> SerialUnit:
        ctx.require(Permissions.CREATE)
        if not (imei1 or serial_number):
            raise ValidationError("A serialized unit needs an IMEI or serial number.")
        self._ensure_unique(session, imei1=imei1, imei2=imei2, serial_number=serial_number)

        unit = SerialUnit(
            item_id=item_id,
            imei1=imei1 or None,
            imei2=imei2 or None,
            serial_number=serial_number or None,
            condition=condition,
            status="in_stock",
            cost_price=money(cost_price),
            sale_price=money(sale_price),
            warehouse_id=warehouse_id,
            warranty_until=warranty_until,
            purchase_document_id=purchase_document_id,
        )
        session.add(unit)
        try:
            session.flush()
        except IntegrityError as exc:  # DB-level duplicate guard
            raise ValidationError("Duplicate IMEI or serial number.") from exc
        self._audit.log(session, ctx, "CREATE", "serial_unit", unit.id)
        return unit

    def _ensure_unique(self, session, *, imei1, imei2, serial_number) -> None:
        for field, value in (
            (SerialUnit.imei1, imei1),
            (SerialUnit.imei2, imei2),
            (SerialUnit.serial_number, serial_number),
        ):
            if not value:
                continue
            exists = session.execute(
                select(SerialUnit.id).where(
                    (SerialUnit.imei1 == value)
                    | (SerialUnit.imei2 == value)
                    | (SerialUnit.serial_number == value)
                )
            ).first()
            if exists:
                raise ValidationError(f"IMEI/serial '{value}' already exists.")

    def find_by_identifier(self, session: Session, identifier: str) -> SerialUnit | None:
        return session.execute(
            select(SerialUnit).where(
                (SerialUnit.imei1 == identifier)
                | (SerialUnit.imei2 == identifier)
                | (SerialUnit.serial_number == identifier)
            )
        ).scalars().first()

    def sell_unit(
        self, session: Session, ctx: SecurityContext, *,
        identifier: str, sale_document_id: int | None = None,
    ) -> SerialUnit:
        ctx.require(Permissions.CREATE)
        unit = self.find_by_identifier(session, identifier)
        if unit is None:
            raise NotFoundError(f"No device with IMEI/serial '{identifier}'.")
        if unit.status == "sold":
            raise ValidationError("Device is already sold.")
        unit.status = "sold"
        unit.sale_document_id = sale_document_id
        session.flush()
        self._audit.log(session, ctx, "EDIT", "serial_unit", unit.id, new_values={"status": "sold"})
        return unit

    def return_unit(
        self, session: Session, ctx: SecurityContext, *, identifier: str
    ) -> SerialUnit:
        ctx.require(Permissions.CREATE)
        unit = self.find_by_identifier(session, identifier)
        if unit is None:
            raise NotFoundError(f"No device with IMEI/serial '{identifier}'.")
        unit.status = "in_stock"
        unit.sale_document_id = None
        session.flush()
        return unit

    def in_stock(self, session: Session, item_id: int | None = None) -> list[SerialUnit]:
        stmt = select(SerialUnit).where(SerialUnit.status == "in_stock")
        if item_id is not None:
            stmt = stmt.where(SerialUnit.item_id == item_id)
        return list(session.execute(stmt).scalars())
