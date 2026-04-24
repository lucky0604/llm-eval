"""User management API — platform admin only.

US-001: List + create users
US-002: Update user role
US-003: Update user status
"""

import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from passlib.context import CryptContext
from app.db import get_db
from app.models.user import User
from app.utils.auth import require_platform_admin

router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# --- Schemas ---

class UserCreate(BaseModel):
    email: str
    password: str
    role: str = "member"  # platform_admin / member
    tenant_id: str | None = None


class UserRoleUpdate(BaseModel):
    role: str  # platform_admin / member


class UserStatusUpdate(BaseModel):
    status: str  # active / disabled


class UserOut(BaseModel):
    id: str
    email: str
    role: str
    tenant_id: str | None
    status: str


def _to_out(u: User) -> UserOut:
    return UserOut(
        id=str(u.id),
        email=u.email,
        role=u.role,
        tenant_id=str(u.tenant_id) if u.tenant_id else None,
        status=u.status,
    )


# --- Endpoints ---

@router.get("", response_model=list[UserOut])
def list_users(admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    """US-001: List all users (admin only)."""
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [_to_out(u) for u in users]


@router.post("", response_model=UserOut, status_code=201)
def create_user(req: UserCreate, admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    """US-001: Create a new user (admin only)."""
    existing = db.query(User).filter(User.email == req.email).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    if req.role not in ("platform_admin", "member"):
        raise HTTPException(status_code=422, detail="Role must be platform_admin or member")

    user = User(
        email=req.email,
        password_hash=pwd_context.hash(req.password),
        role=req.role,
        tenant_id=uuid.UUID(req.tenant_id) if req.tenant_id else None,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return _to_out(user)


@router.put("/{user_id}/role", response_model=UserOut)
def update_role(user_id: str, req: UserRoleUpdate, admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    """US-002: Update user role (admin only)."""
    if req.role not in ("platform_admin", "member"):
        raise HTTPException(status_code=422, detail="Role must be platform_admin or member")

    user = db.query(User).filter(User.id == uuid.UUID(user_id)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Prevent admin from demoting themselves
    if user.id == admin.id and req.role != "platform_admin":
        raise HTTPException(status_code=400, detail="Cannot demote yourself")

    user.role = req.role
    db.commit()
    db.refresh(user)
    return _to_out(user)


@router.put("/{user_id}/status", response_model=UserOut)
def update_status(user_id: str, req: UserStatusUpdate, admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    """US-003: Update user status — active/disabled (admin only)."""
    if req.status not in ("active", "disabled"):
        raise HTTPException(status_code=422, detail="Status must be active or disabled")

    user = db.query(User).filter(User.id == uuid.UUID(user_id)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Prevent admin from disabling themselves
    if user.id == admin.id and req.status == "disabled":
        raise HTTPException(status_code=400, detail="Cannot disable yourself")

    user.status = req.status
    db.commit()
    db.refresh(user)
    return _to_out(user)
