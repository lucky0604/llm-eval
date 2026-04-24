import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.db import get_db
from app.models.judge_model import JudgeModel
from app.models.user import User
from app.models.evaluation import EvaluationRun
from app.utils.auth import get_current_user, require_platform_admin
from app.utils.crypto import encrypt

router = APIRouter()


class JudgeCreate(BaseModel):
    name: str
    base_url: str
    model_name: str
    api_key: str | None = None
    provider_type: str = "openai_compatible"
    temperature: float = 0
    max_tokens: int = 1024
    timeout: int = 60
    description: str | None = None


class JudgeUpdate(BaseModel):
    name: str | None = None
    base_url: str | None = None
    model_name: str | None = None
    api_key: str | None = None
    provider_type: str | None = None
    temperature: float | None = None
    max_tokens: int | None = None
    timeout: int | None = None
    status: str | None = None
    description: str | None = None


class JudgeOut(BaseModel):
    id: str
    name: str
    base_url: str
    model_name: str
    api_key: str | None
    provider_type: str
    temperature: float
    max_tokens: int
    timeout: int
    status: str
    description: str | None


def _to_out(j: JudgeModel) -> JudgeOut:
    return JudgeOut(
        id=str(j.id), name=j.name, base_url=j.base_url, model_name=j.model_name,
        api_key="***" if j.api_key else None, provider_type=j.provider_type,
        temperature=j.temperature, max_tokens=j.max_tokens, timeout=j.timeout,
        status=j.status, description=j.description,
    )


@router.post("", response_model=JudgeOut, status_code=201)
def create_judge(req: JudgeCreate, admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    judge = JudgeModel(
        name=req.name, base_url=req.base_url, model_name=req.model_name,
        api_key=encrypt(req.api_key) if req.api_key else None,
        provider_type=req.provider_type, temperature=req.temperature,
        max_tokens=req.max_tokens, timeout=req.timeout, description=req.description,
        created_by=admin.id,
    )
    db.add(judge)
    db.commit()
    db.refresh(judge)
    return _to_out(judge)


@router.get("", response_model=list[JudgeOut])
def list_judges(status: str = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(JudgeModel)
    if status == "all" and user.role == "platform_admin":
        judges = query.all()
    elif status:
        judges = query.filter(JudgeModel.status == status).all()
    else:
        judges = query.filter(JudgeModel.status == "active").all()
    return [_to_out(j) for j in judges]


@router.get("/{judge_id}", response_model=JudgeOut)
def get_judge(judge_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    judge = db.query(JudgeModel).filter(JudgeModel.id == uuid.UUID(judge_id)).first()
    if not judge:
        raise HTTPException(status_code=404, detail="Judge model not found")
    return _to_out(judge)


@router.put("/{judge_id}", response_model=JudgeOut)
def update_judge(judge_id: str, req: JudgeUpdate, admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    judge = db.query(JudgeModel).filter(JudgeModel.id == uuid.UUID(judge_id)).first()
    if not judge:
        raise HTTPException(status_code=404, detail="Judge model not found")
    for field, value in req.model_dump(exclude_unset=True).items():
        if field == "api_key" and value:
            setattr(judge, field, encrypt(value))
        else:
            setattr(judge, field, value)
    db.commit()
    db.refresh(judge)
    return _to_out(judge)


@router.delete("/{judge_id}")
def delete_judge(judge_id: str, admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    judge = db.query(JudgeModel).filter(JudgeModel.id == uuid.UUID(judge_id)).first()
    if not judge:
        raise HTTPException(status_code=404, detail="Judge model not found")
    refs = db.query(EvaluationRun).filter(EvaluationRun.judge_model_id == judge.id).count()
    if refs > 0:
        raise HTTPException(status_code=409, detail="Cannot delete: judge model is referenced by evaluation runs")
    judge.status = "inactive"
    db.commit()
    return {"status": "ok"}
