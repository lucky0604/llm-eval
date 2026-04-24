import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.db import get_db
from app.models.model_endpoint import ModelEndpoint
from app.models.user import User
from app.models.evaluation import EvaluationRun
from app.utils.auth import get_current_user, require_platform_admin
from app.utils.crypto import encrypt, decrypt

router = APIRouter()


class ModelCreate(BaseModel):
    name: str
    base_url: str
    model_name: str
    api_key: str | None = None
    provider_type: str = "openai_compatible"
    description: str | None = None


class ModelUpdate(BaseModel):
    name: str | None = None
    base_url: str | None = None
    model_name: str | None = None
    api_key: str | None = None
    provider_type: str | None = None
    status: str | None = None
    description: str | None = None


class ModelOut(BaseModel):
    id: str
    name: str
    base_url: str
    model_name: str
    api_key: str | None
    provider_type: str
    status: str
    description: str | None


def _to_out(m: ModelEndpoint) -> ModelOut:
    return ModelOut(
        id=str(m.id), name=m.name, base_url=m.base_url, model_name=m.model_name,
        api_key="***" if m.api_key else None, provider_type=m.provider_type,
        status=m.status, description=m.description,
    )


@router.post("", response_model=ModelOut, status_code=201)
def create_model(req: ModelCreate, admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    model = ModelEndpoint(
        name=req.name, base_url=req.base_url, model_name=req.model_name,
        api_key=encrypt(req.api_key) if req.api_key else None,
        provider_type=req.provider_type, description=req.description,
        created_by=admin.id,
    )
    db.add(model)
    db.commit()
    db.refresh(model)
    return _to_out(model)


@router.get("", response_model=list[ModelOut])
def list_models(status: str = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(ModelEndpoint)
    if status == "all" and user.role == "platform_admin":
        models = query.all()
    elif status:
        models = query.filter(ModelEndpoint.status == status).all()
    else:
        models = query.filter(ModelEndpoint.status == "active").all()
    return [_to_out(m) for m in models]


@router.get("/{model_id}", response_model=ModelOut)
def get_model(model_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    model = db.query(ModelEndpoint).filter(ModelEndpoint.id == uuid.UUID(model_id)).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    return _to_out(model)


@router.put("/{model_id}", response_model=ModelOut)
def update_model(model_id: str, req: ModelUpdate, admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    model = db.query(ModelEndpoint).filter(ModelEndpoint.id == uuid.UUID(model_id)).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    for field, value in req.model_dump(exclude_unset=True).items():
        if field == "api_key" and value:
            setattr(model, field, encrypt(value))
        else:
            setattr(model, field, value)
    db.commit()
    db.refresh(model)
    return _to_out(model)


@router.delete("/{model_id}")
def delete_model(model_id: str, admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    model = db.query(ModelEndpoint).filter(ModelEndpoint.id == uuid.UUID(model_id)).first()
    if not model:
        raise HTTPException(status_code=404, detail="Model not found")
    # Check if any evaluation references this model
    refs = db.query(EvaluationRun).filter(EvaluationRun.target_id == model.id).count()
    if refs > 0:
        raise HTTPException(status_code=409, detail="Cannot delete: model is referenced by evaluation runs")
    model.status = "inactive"
    db.commit()
    return {"status": "ok"}
