import uuid
from sqlalchemy.orm import Session


def resolve_tenant_id_for_new_project(user, db: Session) -> uuid.UUID:
    from app.models.tenant import Tenant

    if user.tenant_id:
        return user.tenant_id

    tenant = db.query(Tenant).filter(Tenant.status == "active").order_by(Tenant.created_at.asc()).first()
    if tenant:
        return tenant.id

    tenant = Tenant(name="Default Tenant")
    db.add(tenant)
    db.flush()
    return tenant.id
