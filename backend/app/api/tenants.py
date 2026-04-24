import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.db import get_db
from app.models.tenant import Tenant
from app.models.user import User
from app.utils.auth import require_platform_admin

router = APIRouter()


class TenantCreate(BaseModel):
    name: str


class TenantOut(BaseModel):
    id: str
    name: str
    status: str


@router.post("", response_model=TenantOut, status_code=201)
def create_tenant(req: TenantCreate, admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    tenant = Tenant(name=req.name)
    db.add(tenant)
    db.commit()
    db.refresh(tenant)
    return TenantOut(id=str(tenant.id), name=tenant.name, status=tenant.status)


@router.get("", response_model=list[TenantOut])
def list_tenants(admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    tenants = db.query(Tenant).all()
    return [TenantOut(id=str(t.id), name=t.name, status=t.status) for t in tenants]
