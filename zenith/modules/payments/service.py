"""Payment service.

Recording a payment is atomic: it writes the ``payments`` row *and* the signed
``account_transactions`` ledger entry that moves the cash/bank balance, inside a
single unit of work. Receipts require ``RECEIVE_PAYMENT``; payments out require
``MAKE_PAYMENT``.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from zenith.core.audit import AuditService
from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.database.base import money
from zenith.core.errors import NotFoundError, ValidationError
from zenith.core.models.finance import Account, AccountTransaction, Payment
from zenith.modules.common import next_number

RECEIPT = "RECEIPT"
PAYMENT = "PAYMENT"


class PaymentService:
    def __init__(self, audit: AuditService | None = None) -> None:
        self._audit = audit or AuditService()

    def record(
        self,
        session: Session,
        ctx: SecurityContext,
        *,
        direction: str,
        account_id: int,
        amount: Decimal | int | str,
        party_id: int | None = None,
        document_id: int | None = None,
        method: str = "cash",
        currency: str = "AFN",
        pay_date: date | None = None,
        notes: str | None = None,
    ) -> Payment:
        if direction not in (RECEIPT, PAYMENT):
            raise ValidationError("direction must be RECEIPT or PAYMENT.")
        ctx.require(
            Permissions.RECEIVE_PAYMENT if direction == RECEIPT else Permissions.MAKE_PAYMENT
        )
        amount_value = money(amount)
        if amount_value <= 0:
            raise ValidationError("Payment amount must be positive.")

        account = session.get(Account, account_id)
        if account is None:
            raise NotFoundError(f"Account {account_id} not found.")

        payment = Payment(
            number=next_number(session, Payment, "RCT" if direction == RECEIPT else "PAY"),
            direction=direction,
            party_id=party_id,
            account_id=account_id,
            document_id=document_id,
            amount=amount_value,
            currency=currency,
            method=method,
            pay_date=pay_date or date.today(),
            notes=notes,
            created_by=ctx.user_id,
        )
        session.add(payment)
        session.flush()

        signed = amount_value if direction == RECEIPT else -amount_value
        session.add(
            AccountTransaction(
                account_id=account_id,
                amount=signed,
                payment_id=payment.id,
                document_id=document_id,
                reason="receipt" if direction == RECEIPT else "payment",
                txn_date=payment.pay_date,
            )
        )
        session.flush()

        # Keep the linked document's paid total in step.
        if document_id is not None:
            from zenith.core.models.documents import Document

            document = session.get(Document, document_id)
            if document is not None:
                delta = amount_value if direction == RECEIPT else -amount_value
                document.paid_total = money(document.paid_total) + delta

        self._audit.log(
            session, ctx,
            "RECEIVE_PAYMENT" if direction == RECEIPT else "MAKE_PAYMENT",
            "payment", payment.id, new_values={"amount": str(amount_value)},
        )
        return payment

    def account_balance(self, session: Session, account_id: int) -> Decimal:
        account = session.get(Account, account_id)
        if account is None:
            raise NotFoundError(f"Account {account_id} not found.")
        total = money(account.opening_balance)
        stmt = select(AccountTransaction.amount).where(
            AccountTransaction.account_id == account_id
        )
        for amount in session.execute(stmt).scalars():
            total += amount
        return total
