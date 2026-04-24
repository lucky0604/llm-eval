import uuid
from types import SimpleNamespace
from unittest.mock import MagicMock

from app.utils.tenant import resolve_tenant_id_for_new_project


def make_query(first_values: list[object]):
    query = MagicMock()
    query.filter.return_value = query
    query.order_by.return_value = query
    query.first.side_effect = first_values
    return query


def test_resolve_tenant_uses_user_tenant_when_present():
    tenant_id = uuid.uuid4()
    user = SimpleNamespace(tenant_id=tenant_id)
    db = MagicMock()

    result = resolve_tenant_id_for_new_project(user, db)

    assert result == tenant_id
    db.query.assert_not_called()


def test_resolve_tenant_uses_oldest_active_tenant_when_user_has_none():
    tenant_id = uuid.uuid4()
    user = SimpleNamespace(tenant_id=None)
    db = MagicMock()
    db.query.return_value = make_query([SimpleNamespace(id=tenant_id)])

    result = resolve_tenant_id_for_new_project(user, db)

    assert result == tenant_id
    db.add.assert_not_called()


def test_resolve_tenant_creates_default_tenant_when_none_exist():
    user = SimpleNamespace(tenant_id=None)
    db = MagicMock()
    db.query.return_value = make_query([None])

    created_id = uuid.uuid4()

    def assign_id():
        created_tenant = db.add.call_args.args[0]
        created_tenant.id = created_id

    db.flush.side_effect = assign_id

    result = resolve_tenant_id_for_new_project(user, db)

    created_tenant = db.add.call_args.args[0]
    assert created_tenant.name == "Default Tenant"
    assert result == created_id
    db.flush.assert_called_once()
