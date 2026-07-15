"""Repair & technical-service engine.

A repair job is a ``REPAIR_ORDER`` document. Device/fault/status/technician
detail lives in the document's ``extra_data`` JSON; spare parts are document
lines that consume inventory when the job is approved (completed). Completion
and delivery are deliberately separate actions, and a permanent per-device
service history is kept because every job is an immutable document.
"""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from zenith.app.constants import DocumentTypeCode, RepairStatus
from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.errors import DomainRuleError, NotFoundError
from zenith.core.models.documents import Document
from zenith.modules.documents import DocumentService, LineInput
from zenith.modules.payments import PaymentService


def _read_extra(document: Document) -> dict:
    if not document.extra_data:
        return {}
    try:
        return json.loads(document.extra_data)
    except json.JSONDecodeError:
        return {}


class RepairEngine:
    def __init__(
        self,
        documents: DocumentService | None = None,
        payments: PaymentService | None = None,
    ) -> None:
        self.documents = documents or DocumentService()
        self.payments = payments or PaymentService()

    def intake(
        self,
        session: Session,
        ctx: SecurityContext,
        *,
        customer_id: int,
        device: str,
        fault: str,
        labor_item_id: int,
        labor_cost: Decimal | int | str = 0,
        parts: list[LineInput] | None = None,
        technician_id: int | None = None,
        estimated_cost: Decimal | int | str = 0,
        accessories: str | None = None,
        doc_date: date | None = None,
    ) -> Document:
        extra = {
            "device": device,
            "fault": fault,
            "technician_id": technician_id,
            "accessories": accessories,
            "estimated_cost": str(estimated_cost),
            "repair_status": RepairStatus.RECEIVED.value,
            "delivered": False,
        }
        lines = [LineInput(item_id=labor_item_id, description="Repair labor",
                           quantity=1, unit_price=labor_cost)]
        lines.extend(parts or [])
        return self.documents.create_document(
            session, ctx, doc_type_code=DocumentTypeCode.REPAIR_ORDER.value,
            party_id=customer_id, lines=lines, doc_date=doc_date,
            extra_data=json.dumps(extra),
        )

    def set_status(
        self, session: Session, ctx: SecurityContext, repair_id: int, status: RepairStatus
    ) -> Document:
        ctx.require(Permissions.EDIT)
        doc = session.get(Document, repair_id)
        if doc is None:
            raise NotFoundError(f"Repair {repair_id} not found.")
        extra = _read_extra(doc)
        extra["repair_status"] = status.value
        doc.extra_data = json.dumps(extra)
        session.flush()
        return doc

    def complete(self, session: Session, ctx: SecurityContext, repair_id: int) -> Document:
        """Mark completed and post part consumption (stock out)."""
        self.set_status(session, ctx, repair_id, RepairStatus.COMPLETED)
        return self.documents.approve_document(session, ctx, repair_id)

    def deliver(self, session: Session, ctx: SecurityContext, repair_id: int) -> Document:
        ctx.require(Permissions.EDIT)
        doc = session.get(Document, repair_id)
        if doc is None:
            raise NotFoundError(f"Repair {repair_id} not found.")
        extra = _read_extra(doc)
        if extra.get("repair_status") != RepairStatus.COMPLETED.value:
            raise DomainRuleError("Repair must be completed before delivery.")
        extra["repair_status"] = RepairStatus.DELIVERED.value
        extra["delivered"] = True
        doc.extra_data = json.dumps(extra)
        session.flush()
        return doc

    def receive_payment(
        self, session: Session, ctx: SecurityContext, *, repair_id: int,
        account_id: int, amount: Decimal | int | str, customer_id: int | None = None,
    ):
        return self.payments.record(
            session, ctx, direction="RECEIPT", account_id=account_id,
            amount=amount, party_id=customer_id, document_id=repair_id,
        )

    def device_history(self, session: Session, customer_id: int) -> list[Document]:
        stmt = select(Document).where(
            Document.doc_type_code == DocumentTypeCode.REPAIR_ORDER.value,
            Document.party_id == customer_id,
            Document.is_deleted.is_(False),
        ).order_by(Document.id)
        return list(session.execute(stmt).scalars())

    @staticmethod
    def status_of(document: Document) -> str:
        return _read_extra(document).get("repair_status", "UNKNOWN")
