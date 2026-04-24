from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.db import get_db
from app.models.settings import PlatformSettings
from app.models.user import User
from app.utils.auth import require_platform_admin
from app.utils.crypto import encrypt, decrypt

router = APIRouter()


class SettingsUpdate(BaseModel):
    langfuse_public_key: str | None = None
    langfuse_secret_key: str | None = None
    langfuse_host: str | None = None
    max_dataset_file_size_mb: int | None = None
    max_concurrent_evaluations: int | None = None


class SettingsOut(BaseModel):
    langfuse_public_key: str | None
    langfuse_host: str | None
    max_dataset_file_size_mb: int
    max_concurrent_evaluations: int


@router.get("/settings", response_model=SettingsOut)
def get_settings(admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    settings = db.query(PlatformSettings).first()
    if not settings:
        settings = PlatformSettings()
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return SettingsOut(
        langfuse_public_key=settings.langfuse_public_key,
        langfuse_host=settings.langfuse_host,
        max_dataset_file_size_mb=settings.max_dataset_file_size_mb,
        max_concurrent_evaluations=settings.max_concurrent_evaluations,
    )


@router.put("/settings", response_model=SettingsOut)
def update_settings(req: SettingsUpdate, admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    settings = db.query(PlatformSettings).first()
    if not settings:
        settings = PlatformSettings()
        db.add(settings)
        db.commit()
        db.refresh(settings)
    for field, value in req.model_dump(exclude_unset=True).items():
        if field == "langfuse_secret_key" and value:
            setattr(settings, field, encrypt(value))
        else:
            setattr(settings, field, value)
    db.commit()
    db.refresh(settings)
    return SettingsOut(
        langfuse_public_key=settings.langfuse_public_key,
        langfuse_host=settings.langfuse_host,
        max_dataset_file_size_mb=settings.max_dataset_file_size_mb,
        max_concurrent_evaluations=settings.max_concurrent_evaluations,
    )
