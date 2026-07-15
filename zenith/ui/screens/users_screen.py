"""User management screen (admin only)."""

from __future__ import annotations

from PyQt6.QtWidgets import QMessageBox, QVBoxLayout, QWidget

from zenith.app.bootstrap import ApplicationContext
from zenith.core.errors import ZenithError
from zenith.modules.users import UserService
from zenith.ui.framework.fields import FieldSpec
from zenith.ui.framework.form_dialog import prompt_form
from zenith.ui.framework.list_screen import ListScreen


class UsersScreen(QWidget):
    def __init__(self, context: ApplicationContext) -> None:
        super().__init__()
        self._ctx = context
        self._service = UserService()

        layout = QVBoxLayout(self)
        can_manage = context.security.has("MANAGE_USERS") if context.security else False
        self.list = ListScreen(
            title="Users & Permissions",
            columns=["Username", "Full name", "Active", "Roles"],
            load=self._load,
            on_new=self._new if can_manage else None,
            can_create=can_manage,
        )
        layout.addWidget(self.list)

    def _load(self, term: str, page: int):
        with self._ctx.database.session() as s:
            rows, ids = [], []
            for user in self._service.list_users(s):
                if term and term.lower() not in user.username.lower():
                    continue
                roles = ", ".join(r.name for r in user.roles)
                rows.append([user.username, user.full_name or "",
                             "Yes" if user.is_active else "No", roles])
                ids.append(user.id)
            return rows, ids

    def _new(self) -> None:
        with self._ctx.database.session() as s:
            role_names = [r.name for r in self._service.list_roles(s)]
        fields = [
            FieldSpec("username", "Username", required=True),
            FieldSpec("full_name", "Full name"),
            FieldSpec("password", "Password", required=True),
            FieldSpec("role", "Role", kind="choice", choices=role_names or ["Administrator"]),
            FieldSpec("is_active", "Active", kind="bool", default=True),
        ]
        values = prompt_form("New User", fields)
        if values is None:
            return
        try:
            with self._ctx.database.unit_of_work() as s:
                self._service.create_user(
                    s, self._ctx.security, username=values["username"],
                    password=values["password"], full_name=values["full_name"] or None,
                    role_names=[values["role"]] if values.get("role") else None,
                    is_active=values["is_active"],
                )
        except ZenithError as exc:
            QMessageBox.warning(self, "Could not save", str(exc))
            return
        self.list.reload()
