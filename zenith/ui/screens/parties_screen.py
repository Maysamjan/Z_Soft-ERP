"""Contacts / parties screen (customers, suppliers, …)."""

from __future__ import annotations

from PyQt6.QtWidgets import QMessageBox, QVBoxLayout, QWidget

from zenith.app.bootstrap import ApplicationContext
from zenith.core.errors import ZenithError
from zenith.core.models.parties import Party
from zenith.modules.parties import PartyService
from zenith.ui.framework.fields import FieldSpec
from zenith.ui.framework.form_dialog import prompt_form
from zenith.ui.framework.list_screen import ListScreen

_ROLE_CHOICES = ["CUSTOMER", "SUPPLIER", "EMPLOYEE", "TECHNICIAN", "STUDENT", "TEACHER", "PARENT"]


class PartiesScreen(QWidget):
    def __init__(self, context: ApplicationContext, default_role: str = "CUSTOMER") -> None:
        super().__init__()
        self._ctx = context
        self._service = PartyService()
        self._default_role = default_role

        layout = QVBoxLayout(self)
        self.list = ListScreen(
            title="Contacts",
            columns=["Name", "Phone", "Email", "Roles", "Opening balance"],
            load=self._load,
            on_new=self._new,
            can_create=context.security.has("CREATE") if context.security else True,
        )
        layout.addWidget(self.list)

    def _load(self, term: str, page: int):
        with self._ctx.database.session() as s:
            query = s.query(Party).filter(Party.is_deleted.is_(False))
            if term:
                like = f"%{term}%"
                query = query.filter(Party.name.ilike(like))
            query = query.order_by(Party.name).limit(25).offset(page * 25)
            rows, ids = [], []
            for p in query:
                roles = ", ".join(r.role_code for r in p.roles)
                rows.append([p.name, p.phone or "", p.email or "", roles, str(p.opening_balance)])
                ids.append(p.id)
            return rows, ids

    def _new(self) -> None:
        fields = [
            FieldSpec("name", "Name", required=True),
            FieldSpec("role", "Role", kind="choice", choices=_ROLE_CHOICES, default=self._default_role),
            FieldSpec("phone", "Phone"),
            FieldSpec("email", "Email"),
            FieldSpec("opening_balance", "Opening balance", kind="decimal", default="0"),
        ]
        values = prompt_form("New Contact", fields)
        if values is None:
            return
        try:
            with self._ctx.database.unit_of_work() as s:
                self._service.create(
                    s, self._ctx.security, name=values["name"], roles=[values["role"]],
                    phone=values["phone"] or None, email=values["email"] or None,
                    opening_balance=values["opening_balance"] or 0,
                )
        except ZenithError as exc:
            QMessageBox.warning(self, "Could not save", str(exc))
            return
        self.list.reload()
