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
    langfuse_secret_key_configured: bool = False
    langfuse_validation_status: str | None = None
    max_dataset_file_size_mb: int
    max_concurrent_evaluations: int


def _settings_out(settings: PlatformSettings, langfuse_validation_status: str | None = None) -> SettingsOut:
    return SettingsOut(
        langfuse_public_key=settings.langfuse_public_key,
        langfuse_host=settings.langfuse_host,
        langfuse_secret_key_configured=bool(settings.langfuse_secret_key),
        langfuse_validation_status=langfuse_validation_status,
        max_dataset_file_size_mb=settings.max_dataset_file_size_mb,
        max_concurrent_evaluations=settings.max_concurrent_evaluations,
    )


class LangfuseValidateInput(BaseModel):
    public_key: str | None = None
    host: str | None = None
    secret_key: str | None = None


class LangfuseValidationOut(BaseModel):
    valid: bool
    error: str | None = None


@router.get("/settings", response_model=SettingsOut)
def get_settings(admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    settings = db.query(PlatformSettings).first()
    if not settings:
        settings = PlatformSettings()
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return _settings_out(settings)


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

    langfuse_validation_status = None
    if settings.langfuse_public_key:
        validation = _validate_langfuse_config(
            public_key=settings.langfuse_public_key,
            host=settings.langfuse_host,
            secret_key=decrypt(settings.langfuse_secret_key) if settings.langfuse_secret_key else None,
        )
        langfuse_validation_status = "OK: Langfuse configuration validated" if validation.valid else f"Error: {validation.error}"

    return _settings_out(settings, langfuse_validation_status=langfuse_validation_status)


def _validate_langfuse_config(public_key: str | None, host: str | None, secret_key: str | None) -> LangfuseValidationOut:
    """Low-level validation helper for Langfuse configuration.

    Returns a simple success flag and an optional error message. This helper is kept
    small and local so tests can import and exercise it without needing API routing.
    """
    if not public_key:
        return LangfuseValidationOut(valid=False, error="Missing Langfuse public_key")
    # Basic host validation if provided
    if host is not None and host != "" and not host.startswith("http://") and not host.startswith("https://"):
        return LangfuseValidationOut(valid=False, error="Langfuse host must be a valid URL (http(s)://...) or empty for default.")

    try:
        from langfuse import Langfuse
        client = Langfuse(public_key=public_key, secret_key=secret_key or "", host=host or "https://cloud.langfuse.com")
        # Try a lightweight compatibility check if available
        if hasattr(client, 'health'):
            client.health()
        elif hasattr(client, 'ping'):
            client.ping()
        return LangfuseValidationOut(valid=True, error=None)
    except Exception as e:
        return LangfuseValidationOut(valid=False, error=f"Langfuse initialization failed: {e}")


@router.post("/settings/validate_langfuse", response_model=LangfuseValidationOut)
def validate_langfuse_settings(req: LangfuseValidateInput, admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    """API endpoint to validate a Langfuse configuration snippet.

    This does not persist any credentials; it only validates correctness and reachability
    of the provided keys/host.
    """
    result = _validate_langfuse_config(req.public_key, req.host, req.secret_key)
    return result
