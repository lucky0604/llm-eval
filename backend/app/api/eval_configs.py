import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.db import get_db
from app.models.project import Project
from app.models.evaluation import EvaluationConfig
from app.models.user import User, ProjectMember
from app.utils.auth import get_current_user
from app.eval.schema_validation import validate_metrics_for_schema

router = APIRouter()


class EvalConfigCreate(BaseModel):
    project_id: str
    name: str
    target_id: str
    metrics: list[str]
    metric_thresholds: dict
    judge_model_id: str
    concurrency: int = 5
    timeout_per_sample: int = 30


class EvalConfigUpdate(BaseModel):
    name: str | None = None
    target_id: str | None = None
    metrics: list[str] | None = None
    metric_thresholds: dict | None = None
    judge_model_id: str | None = None
    concurrency: int | None = None
    timeout_per_sample: int | None = None


class EvalConfigOut(BaseModel):
    id: str
    tenant_id: str
    project_id: str
    name: str
    target_id: str
    metrics: list[str]
    metric_thresholds: dict
    judge_model_id: str
    concurrency: int
    timeout_per_sample: int


def _ensure_project_access(project: Project | None, user: User, db: Session) -> Project:
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if user.role == "platform_admin":
        return project

    membership = db.query(ProjectMember).filter(
        ProjectMember.project_id == project.id,
        ProjectMember.user_id == user.id,
    ).first()
    if not membership:
        raise HTTPException(status_code=403, detail="No access to this project")
    return project


def _ensure_config_access(config: EvaluationConfig | None, user: User, db: Session) -> EvaluationConfig:
    if not config:
        raise HTTPException(status_code=404, detail="Config not found")
    project = db.query(Project).filter(Project.id == config.project_id).first()
    _ensure_project_access(project, user, db)
    return config


@router.post("", response_model=EvalConfigOut, status_code=201)
def create_config(req: EvalConfigCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = _ensure_project_access(
        db.query(Project).filter(Project.id == uuid.UUID(req.project_id)).first(),
        user,
        db,
    )
    config = EvaluationConfig(
        tenant_id=project.tenant_id,
        project_id=uuid.UUID(req.project_id), name=req.name,
        target_id=uuid.UUID(req.target_id), metrics=req.metrics,
        metric_thresholds=req.metric_thresholds, judge_model_id=uuid.UUID(req.judge_model_id),
        concurrency=req.concurrency, timeout_per_sample=req.timeout_per_sample,
        created_by=user.id,
    )
    db.add(config)
    db.commit()
    db.refresh(config)
    return EvalConfigOut(
        id=str(config.id), tenant_id=str(config.tenant_id), project_id=str(config.project_id),
        name=config.name, target_id=str(config.target_id), metrics=config.metrics,
        metric_thresholds=config.metric_thresholds, judge_model_id=str(config.judge_model_id),
        concurrency=config.concurrency, timeout_per_sample=config.timeout_per_sample,
    )


@router.get("", response_model=list[EvalConfigOut])
def list_configs(project_id: str = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(EvaluationConfig)
    if project_id:
        project = _ensure_project_access(
            db.query(Project).filter(Project.id == uuid.UUID(project_id)).first(),
            user,
            db,
        )
        query = query.filter(EvaluationConfig.project_id == project.id)
    elif user.role != "platform_admin":
        member_ids = db.query(ProjectMember.project_id).filter(ProjectMember.user_id == user.id).subquery()
        query = query.filter(EvaluationConfig.project_id.in_(member_ids))

    configs = query.all()
    return [EvalConfigOut(
        id=str(c.id), tenant_id=str(c.tenant_id), project_id=str(c.project_id),
        name=c.name, target_id=str(c.target_id), metrics=c.metrics,
        metric_thresholds=c.metric_thresholds, judge_model_id=str(c.judge_model_id),
        concurrency=c.concurrency, timeout_per_sample=c.timeout_per_sample,
    ) for c in configs]


@router.get("/{config_id}", response_model=EvalConfigOut)
def get_config(config_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    config = _ensure_config_access(
        db.query(EvaluationConfig).filter(EvaluationConfig.id == uuid.UUID(config_id)).first(),
        user,
        db,
    )
    return EvalConfigOut(
        id=str(config.id), tenant_id=str(config.tenant_id), project_id=str(config.project_id),
        name=config.name, target_id=str(config.target_id), metrics=config.metrics,
        metric_thresholds=config.metric_thresholds, judge_model_id=str(config.judge_model_id),
        concurrency=config.concurrency, timeout_per_sample=config.timeout_per_sample,
    )


@router.put("/{config_id}", response_model=EvalConfigOut)
def update_config(config_id: str, req: EvalConfigUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    config = _ensure_config_access(
        db.query(EvaluationConfig).filter(EvaluationConfig.id == uuid.UUID(config_id)).first(),
        user,
        db,
    )
    for field, value in req.model_dump(exclude_unset=True).items():
        if field in ("target_id", "judge_model_id") and value:
            value = uuid.UUID(value)
        setattr(config, field, value)
    db.commit()
    db.refresh(config)
    return EvalConfigOut(
        id=str(config.id), tenant_id=str(config.tenant_id), project_id=str(config.project_id),
        name=config.name, target_id=str(config.target_id), metrics=config.metrics,
        metric_thresholds=config.metric_thresholds, judge_model_id=str(config.judge_model_id),
        concurrency=config.concurrency, timeout_per_sample=config.timeout_per_sample,
    )


@router.delete("/{config_id}")
def delete_config(config_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    config = _ensure_config_access(
        db.query(EvaluationConfig).filter(EvaluationConfig.id == uuid.UUID(config_id)).first(),
        user,
        db,
    )
    db.delete(config)
    db.commit()
    return {"status": "ok"}
