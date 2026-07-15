"""Action-based permission catalogue.

Permissions are coarse actions (VIEW, CREATE, APPROVE, ...) rather than one
permission per screen. They are enforced in the service layer, not only in the
UI, because hiding a button is not security.
"""

from __future__ import annotations


class Permissions:
    VIEW = "VIEW"
    CREATE = "CREATE"
    EDIT = "EDIT"
    DELETE = "DELETE"
    APPROVE = "APPROVE"
    CANCEL = "CANCEL"
    PRINT = "PRINT"
    EXPORT = "EXPORT"
    REOPEN = "REOPEN"
    VIEW_COST = "VIEW_COST"
    VIEW_PROFIT = "VIEW_PROFIT"
    CHANGE_PRICE = "CHANGE_PRICE"
    APPLY_DISCOUNT = "APPLY_DISCOUNT"
    RECEIVE_PAYMENT = "RECEIVE_PAYMENT"
    MAKE_PAYMENT = "MAKE_PAYMENT"
    MANAGE_USERS = "MANAGE_USERS"
    MANAGE_SETTINGS = "MANAGE_SETTINGS"
    BACKUP = "BACKUP"
    RESTORE = "RESTORE"


ALL_PERMISSIONS: tuple[str, ...] = tuple(
    value
    for name, value in vars(Permissions).items()
    if not name.startswith("_") and isinstance(value, str)
)


# Default permission sets per built-in role. Only roles a profile requests are
# actually created during setup.
ROLE_PERMISSIONS: dict[str, tuple[str, ...]] = {
    "Administrator": ALL_PERMISSIONS,
    "Manager": (
        Permissions.VIEW,
        Permissions.CREATE,
        Permissions.EDIT,
        Permissions.APPROVE,
        Permissions.CANCEL,
        Permissions.PRINT,
        Permissions.EXPORT,
        Permissions.VIEW_COST,
        Permissions.VIEW_PROFIT,
        Permissions.CHANGE_PRICE,
        Permissions.APPLY_DISCOUNT,
        Permissions.RECEIVE_PAYMENT,
        Permissions.MAKE_PAYMENT,
    ),
    "Accountant": (
        Permissions.VIEW,
        Permissions.CREATE,
        Permissions.EDIT,
        Permissions.PRINT,
        Permissions.EXPORT,
        Permissions.VIEW_COST,
        Permissions.VIEW_PROFIT,
        Permissions.RECEIVE_PAYMENT,
        Permissions.MAKE_PAYMENT,
    ),
    "Cashier": (
        Permissions.VIEW,
        Permissions.CREATE,
        Permissions.PRINT,
        Permissions.RECEIVE_PAYMENT,
        Permissions.APPLY_DISCOUNT,
    ),
    "Salesperson": (
        Permissions.VIEW,
        Permissions.CREATE,
        Permissions.PRINT,
    ),
    "Storekeeper": (
        Permissions.VIEW,
        Permissions.CREATE,
        Permissions.EDIT,
    ),
    "Technician": (
        Permissions.VIEW,
        Permissions.CREATE,
        Permissions.EDIT,
    ),
    "Teacher": (
        Permissions.VIEW,
        Permissions.CREATE,
        Permissions.EDIT,
    ),
    "Registrar": (
        Permissions.VIEW,
        Permissions.CREATE,
        Permissions.EDIT,
        Permissions.PRINT,
        Permissions.RECEIVE_PAYMENT,
    ),
    "Receptionist": (
        Permissions.VIEW,
        Permissions.CREATE,
        Permissions.PRINT,
    ),
}
