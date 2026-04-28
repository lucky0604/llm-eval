import uuid
import asyncio
import threading
import json
from collections import deque
from datetime import datetime, timezone
from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.db import get_db
from app.models.evaluation import EvaluationRun, EvaluationConfig, SampleResult
from app.models.dataset import DatasetVersion, Dataset
from app.models.model_endpoint import ModelEndpoint
from app.models.judge_model import JudgeModel
from app.models.settings import PlatformSettings
from app.models.user import User
from app.utils.auth import get_current_user
from app.utils.project_access import require_project_access
from app.utils.crypto import decrypt
from app.eval.schema_validation import validate_metrics_for_schema

router = APIRouter()

# In-memory queue for evaluation runs
eval_queue: deque = deque()
queue_lock = threading.Lock()
cancel_events: dict[str, threading.Event] = {}


def _schedule_evaluation_execution(run_id: str, cancel_event: threading.Event):
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        threading.Thread(
            target=lambda: asyncio.run(_execute_evaluation(run_id, cancel_event)),
            daemon=True,
        ).start()
        return

    loop.create_task(_execute_evaluation(run_id, cancel_event))


class EvaluationCreate(BaseModel):
    config_id: str
    dataset_version_id: str


class BasicEvaluationCreate(BaseModel):
    project_id: str
    target_id: str
    dataset_version_id: str


class EvaluationOut(BaseModel):
    id: str
    mode: str
    config_id: str | None
    target_id: str
    dataset_version_id: str
    judge_model_id: str | None
    status: str
    summary_results: dict | None
    total_samples: int | None
    succeeded_samples: int | None
    failed_samples: int | None
    error_message: str | None
    started_at: str | None
    completed_at: str | None


class SampleOut(BaseModel):
    id: str
    sample_index: int
    input: str
    actual_output: str
    expected_output: str | None
    retrieval_context: list | None
    metric_scores: dict
    judge_reasons: dict | None
    langfuse_trace_id: str | None
    error: str | None


def _run_out(run: EvaluationRun) -> EvaluationOut:
    return EvaluationOut(
        id=str(run.id), mode=run.mode,
        config_id=str(run.config_id) if run.config_id else None,
        target_id=str(run.target_id),
        dataset_version_id=str(run.dataset_version_id),
        judge_model_id=str(run.judge_model_id) if run.judge_model_id else None,
        status=run.status, summary_results=run.summary_results,
        total_samples=run.total_samples, succeeded_samples=run.succeeded_samples,
        failed_samples=run.failed_samples, error_message=run.error_message,
        started_at=run.started_at.isoformat() if run.started_at else None,
        completed_at=run.completed_at.isoformat() if run.completed_at else None,
    )


@router.post("", response_model=EvaluationOut, status_code=201)
def create_evaluation(
    req: EvaluationCreate,
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    config = db.query(EvaluationConfig).filter(EvaluationConfig.id == uuid.UUID(req.config_id)).first()
    if not config:
        raise HTTPException(status_code=404, detail="配置不存在")
    require_project_access(config.project_id, user, db)

    dataset_version = db.query(DatasetVersion).filter(
        DatasetVersion.id == uuid.UUID(req.dataset_version_id)
    ).first()
    if not dataset_version:
        raise HTTPException(status_code=404, detail="数据集版本不存在")

    # Validate metrics against dataset schema
    dataset = db.query(Dataset).filter(Dataset.id == dataset_version.dataset_id).first()
    if dataset:
        errors = validate_metrics_for_schema(config.metrics, dataset.schema_type, dataset_version.schema_snapshot)
        if errors:
            raise HTTPException(status_code=400, detail=f"指标与 Schema 不兼容: {errors}")

    target = db.query(ModelEndpoint).filter(ModelEndpoint.id == config.target_id, ModelEndpoint.status == "active").first()
    if not target:
        raise HTTPException(status_code=400, detail="目标模型未激活")

    judge = db.query(JudgeModel).filter(JudgeModel.id == config.judge_model_id, JudgeModel.status == "active").first()
    if not judge:
        raise HTTPException(status_code=400, detail="评判模型未激活")

    # Check max concurrent
    settings = db.query(PlatformSettings).first()
    max_concurrent = settings.max_concurrent_evaluations if settings else 1
    running_count = db.query(EvaluationRun).filter(
        EvaluationRun.status.in_(["running", "pending"])
    ).count()

    initial_status = "queued" if running_count >= max_concurrent else "pending"

    run = EvaluationRun(
        tenant_id=config.tenant_id, project_id=config.project_id,
        config_id=config.id, target_id=config.target_id,
        dataset_version_id=uuid.UUID(req.dataset_version_id),
        judge_model_id=config.judge_model_id, mode="scored", status=initial_status,
        created_by=user.id,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    if initial_status == "queued":
        with queue_lock:
            eval_queue.append(str(run.id))
    else:
        # Set up cancel event and start evaluation
        cancel_event = threading.Event()
        cancel_events[str(run.id)] = cancel_event
        background_tasks.add_task(_execute_evaluation, str(run.id), cancel_event)

    return _run_out(run)


@router.post("/basic", response_model=EvaluationOut, status_code=201)
def create_basic_evaluation(
    req: BasicEvaluationCreate,
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = require_project_access(uuid.UUID(req.project_id), user, db)

    dataset_version = db.query(DatasetVersion).filter(
        DatasetVersion.id == uuid.UUID(req.dataset_version_id)
    ).first()
    if not dataset_version:
        raise HTTPException(status_code=404, detail="数据集版本不存在")

    dataset = db.query(Dataset).filter(Dataset.id == dataset_version.dataset_id).first()
    if not dataset or dataset.project_id != project.id:
        raise HTTPException(status_code=400, detail="数据集版本不属于所选项目")

    target = db.query(ModelEndpoint).filter(
        ModelEndpoint.id == uuid.UUID(req.target_id), ModelEndpoint.status == "active"
    ).first()
    if not target:
        raise HTTPException(status_code=400, detail="目标模型未激活")

    settings = db.query(PlatformSettings).first()
    max_concurrent = settings.max_concurrent_evaluations if settings else 1
    running_count = db.query(EvaluationRun).filter(
        EvaluationRun.status.in_(["running", "pending"])
    ).count()

    initial_status = "queued" if running_count >= max_concurrent else "pending"

    run = EvaluationRun(
        tenant_id=project.tenant_id, project_id=project.id,
        config_id=None, target_id=target.id,
        dataset_version_id=uuid.UUID(req.dataset_version_id),
        judge_model_id=None, mode="basic", status=initial_status,
        created_by=user.id,
    )
    db.add(run)
    db.commit()
    db.refresh(run)

    if initial_status == "queued":
        with queue_lock:
            eval_queue.append(str(run.id))
    else:
        cancel_event = threading.Event()
        cancel_events[str(run.id)] = cancel_event
        background_tasks.add_task(_execute_evaluation, str(run.id), cancel_event)

    return _run_out(run)


async def _execute_evaluation(run_id: str, cancel_event: threading.Event):
    from app.services.storage_service import download_file
    from app.eval.runner import run_evaluation, run_basic_evaluation
    from app.db import create_session

    db = create_session()
    try:
        run = db.query(EvaluationRun).filter(EvaluationRun.id == uuid.UUID(run_id)).first()
        if not run:
            return

        target = db.query(ModelEndpoint).filter(ModelEndpoint.id == run.target_id).first()
        dataset_version = db.query(DatasetVersion).filter(DatasetVersion.id == run.dataset_version_id).first()
        settings = db.query(PlatformSettings).first()

        run.status = "running"
        run.started_at = datetime.now(timezone.utc)
        db.commit()

        content = download_file(dataset_version.file_path)
        rows = [json.loads(line) for line in content.decode("utf-8").strip().split("\n")]
        run.total_samples = len(rows)
        db.commit()

        target_config = {
            "base_url": target.base_url,
            "model_name": target.model_name,
            "api_key": decrypt(target.api_key) if target.api_key else None,
        }

        langfuse_config = {}
        if settings and settings.langfuse_public_key:
            langfuse_config = {
                "public_key": settings.langfuse_public_key,
                "secret_key": decrypt(settings.langfuse_secret_key) if settings.langfuse_secret_key else "",
                "host": settings.langfuse_host or "",
            }

        if run.mode == "basic":
            await asyncio.to_thread(
                run_basic_evaluation,
                run_id=run_id,
                target_config=target_config,
                dataset_rows=rows,
                langfuse_config=langfuse_config,
                cancel_event=cancel_event,
                concurrency=5,
            )
        else:
            config = db.query(EvaluationConfig).filter(EvaluationConfig.id == run.config_id).first()
            judge = db.query(JudgeModel).filter(JudgeModel.id == run.judge_model_id).first()
            judge_config = {
                "base_url": judge.base_url,
                "model_name": judge.model_name,
                "api_key": decrypt(judge.api_key) if judge.api_key else None,
                "temperature": judge.temperature,
                "max_tokens": judge.max_tokens,
                "timeout": judge.timeout,
            }
            await asyncio.to_thread(
                run_evaluation,
                run_id=run_id,
                judge_config=judge_config,
                target_config=target_config,
                dataset_rows=rows,
                metric_names=config.metrics,
                thresholds=config.metric_thresholds,
                langfuse_config=langfuse_config,
                cancel_event=cancel_event,
                concurrency=config.concurrency,
            )

        db.refresh(run)

    except Exception as e:
        run = db.query(EvaluationRun).filter(EvaluationRun.id == uuid.UUID(run_id)).first()
        if run:
            run.status = "failed"
            run.error_message = str(e)[:2000]
            run.completed_at = datetime.now(timezone.utc)
            db.commit()
    finally:
        db.close()
        cancel_events.pop(run_id, None)
        _process_queue()


def _process_queue():
    """Start the next queued evaluation after one completes."""
    from app.db import SessionLocal
    db = SessionLocal()
    try:
        settings = db.query(PlatformSettings).first()
        max_concurrent = settings.max_concurrent_evaluations if settings else 1
        running_count = db.query(EvaluationRun).filter(
            EvaluationRun.status.in_(["running", "pending"])
        ).count()

        if running_count < max_concurrent:
            with queue_lock:
                while eval_queue:
                    next_id = eval_queue.popleft()
                    run = db.query(EvaluationRun).filter(EvaluationRun.id == uuid.UUID(next_id)).first()
                    if run and run.status == "queued":
                        run.status = "pending"
                        db.commit()
                        cancel_event = threading.Event()
                        cancel_events[next_id] = cancel_event
                        _schedule_evaluation_execution(next_id, cancel_event)
                        break
    finally:
        db.close()


@router.get("", response_model=list[EvaluationOut])
def list_evaluations(project_id: str = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(EvaluationRun)
    if project_id:
        project = require_project_access(uuid.UUID(project_id), user, db)
        query = query.filter(EvaluationRun.project_id == project.id)
    elif user.role != "platform_admin":
        member_ids = db.query(ProjectMember.project_id).filter(ProjectMember.user_id == user.id).subquery()
        query = query.filter(EvaluationRun.project_id.in_(member_ids))
    runs = query.order_by(EvaluationRun.created_at.desc()).all()
    return [_run_out(r) for r in runs]


@router.get("/{run_id}", response_model=EvaluationOut)
def get_evaluation(run_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    run = db.query(EvaluationRun).filter(EvaluationRun.id == uuid.UUID(run_id)).first()
    if not run:
        raise HTTPException(status_code=404, detail="评估任务不存在")
    require_project_access(run.project_id, user, db)
    return _run_out(run)


@router.post("/{run_id}/cancel")
def cancel_evaluation(run_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    run = db.query(EvaluationRun).filter(EvaluationRun.id == uuid.UUID(run_id)).first()
    if not run:
        raise HTTPException(status_code=404, detail="评估任务不存在")
    require_project_access(run.project_id, user, db)
    if run.status not in ("running", "pending", "queued"):
        raise HTTPException(status_code=400, detail=f"无法取消状态为 {run.status} 的任务")
    # Set cancel event (cooperative cancel)
    event = cancel_events.get(run_id)
    if event:
        event.set()
    run.status = "cancelled"
    run.completed_at = datetime.now(timezone.utc)
    db.commit()
    return {"status": "ok"}


@router.get("/{run_id}/metrics")
def get_metrics(run_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    run = db.query(EvaluationRun).filter(EvaluationRun.id == uuid.UUID(run_id)).first()
    if not run:
        raise HTTPException(status_code=404, detail="评估任务不存在")
    require_project_access(run.project_id, user, db)
    return run.summary_results or {}


@router.get("/{run_id}/samples", response_model=list[SampleOut])
def get_samples(
    run_id: str,
    offset: int = 0,
    limit: int = 50,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    run = db.query(EvaluationRun).filter(EvaluationRun.id == uuid.UUID(run_id)).first()
    if not run:
        raise HTTPException(status_code=404, detail="评估任务不存在")
    require_project_access(run.project_id, user, db)
    samples = db.query(SampleResult).filter(
        SampleResult.run_id == uuid.UUID(run_id)
    ).order_by(SampleResult.sample_index).offset(offset).limit(limit).all()
    return [SampleOut(
        id=str(s.id), sample_index=s.sample_index, input=s.input,
        actual_output=s.actual_output, expected_output=s.expected_output,
        retrieval_context=s.retrieval_context, metric_scores=s.metric_scores,
        judge_reasons=s.judge_reasons, langfuse_trace_id=s.langfuse_trace_id,
        error=s.error,
    ) for s in samples]


@router.get("/{run_id}/langfuse-link")
def get_langfuse_link(run_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    run = db.query(EvaluationRun).filter(EvaluationRun.id == uuid.UUID(run_id)).first()
    if not run:
        raise HTTPException(status_code=404, detail="评估任务不存在")
    require_project_access(run.project_id, user, db)
    settings = db.query(PlatformSettings).first()
    if not settings or not settings.langfuse_host:
        raise HTTPException(status_code=404, detail="Langfuse 未配置")
    link = f"{settings.langfuse_host}/trace?tags=run_id:{run_id}"
    return {"url": link}
