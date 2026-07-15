"""Password hashing, authentication and authorization tests."""

from __future__ import annotations

import pytest

from zenith.core.authorization import Permissions
from zenith.core.authorization.security_context import SecurityContext
from zenith.core.errors import AuthenticationError, AuthorizationError, DomainRuleError
from zenith.core.security import hash_password, needs_rehash, verify_password


def test_password_hashing_roundtrip():
    hashed = hash_password("s3cret!")
    assert hashed != "s3cret!"
    assert verify_password("s3cret!", hashed)
    assert not verify_password("wrong", hashed)


def test_password_hash_is_salted():
    assert hash_password("same") != hash_password("same")
    assert not needs_rehash(hash_password("x"))


def test_login_success_and_failure(retail_install):
    from zenith.core.authentication import AuthService

    with retail_install.uow() as s:
        ctx = AuthService().login(s, "admin", "admin123")
    assert ctx.username == "admin"

    with retail_install.uow() as s:
        with pytest.raises(AuthenticationError):
            AuthService().login(s, "admin", "bad-password")


def test_permission_denied_in_service_layer(retail_install):
    from zenith.modules.parties import PartyService

    limited = SecurityContext(user_id=99, username="cashier", permissions=frozenset({Permissions.VIEW}))
    with retail_install.uow() as s:
        with pytest.raises(AuthorizationError):
            PartyService().create(s, limited, name="Nope", roles=["CUSTOMER"])


def test_superadmin_has_all_permissions():
    ctx = SecurityContext.system()
    ctx.require(Permissions.MANAGE_USERS)
    ctx.require(Permissions.APPROVE)
    assert ctx.has(Permissions.BACKUP)


def test_approved_document_cannot_be_deleted(retail_install):
    from zenith.core.models.finance import Account
    from zenith.modules.catalog import CatalogService
    from zenith.modules.documents import DocumentService, LineInput
    from zenith.modules.inventory import InventoryService

    ctx = retail_install.context
    with retail_install.uow() as s:
        item = CatalogService().create_item(s, ctx, name="Widget", cost_price=5, sale_price=8)
        wh = InventoryService().default_warehouse(s)
        # Stock it so the sale can be approved.
        InventoryService().adjust_stock(s, ctx, item_id=item.id, warehouse_id=wh.id, quantity=10)
        doc = DocumentService().create_document(
            s, ctx, doc_type_code="SALE", lines=[LineInput(item_id=item.id, quantity=1, unit_price=8)],
        )
        DocumentService().approve_document(s, ctx, doc.id)
        doc_id = doc.id

    with retail_install.uow() as s:
        with pytest.raises(DomainRuleError):
            DocumentService().delete_document(s, ctx, doc_id)
