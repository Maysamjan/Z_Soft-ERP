"""Expense service (atomic: expense row + cash ledger entry)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from zenith.core.audit import AuditService
from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.database.base import money
from zenith.core.errors import NotFoundError, ValidationError
from zenith.core.models.finance import (
    Account,
    AccountTransaction,
    Expense,
    ExpenseCategory,
)
from zenith.modules.common import next_number


class ExpenseService:
    def __init__(self, audit: AuditService | None = None) -> None:
        self._audit = audit or AuditService()

    def create_category(
        self, session: Session, ctx: SecurityContext, name: str
    ) -> ExpenseCategory:
        ctx.require(Permissions.CREATE)
        category = ExpenseCategory(name=name)
        session.add(category)
        session.flush()
        return category

    def record(
        self,
        session: Session,
        ctx: SecurityContext,
        *,
        account_id: int,
        amount: Decimal | int | str,
        category_id: int | None = None,
        description: str | None = None,
        currency: str = "AFN",
        expense_date: date | None = None,
    ) -> Expense:
        ctx.require(Permissions.CREATE)
        amount_value = money(amount)
        if amount_value <= 0:
            raise ValidationError("Expense amount must be positive.")
        account = session.get(Account, account_id)
        if account is None:
            raise NotFoundError(f"Account {account_id} not found.")

        expense = Expense(
            number=next_number(session, Expense, "EXP"),
            category_id=category_id,
            account_id=account_id,
            amount=amount_value,
            currency=currency,
            description=description,
            expense_date=expense_date or date.today(),
            created_by=ctx.user_id,
        )
        session.add(expense)
        session.flush()
        session.add(
            AccountTransaction(
                account_id=account_id,
                amount=-amount_value,  # money leaves the account
                reason="expense",
                txn_date=expense.expense_date,
            )
        )
        session.flush()
        self._audit.log(
            session, ctx, "CREATE", "expense", expense.id,
            new_values={"amount": str(amount_value)},
        )
        return expense
