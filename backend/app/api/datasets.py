import uuid
import json
import csv
import io
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.db import get_db
from app.models.dataset import Dataset, DatasetVersion
from app.models.project import Project
from app.models.evaluation import EvaluationRun
from app.models.user import User, ProjectMember
from app.utils.auth import get_current_user
from app.utils.project_access import require_project_access, require_project_admin
from app.services.storage_service import get_minio_client, upload_file, download_file

router = APIRouter()


class DatasetCreate(BaseModel):
    project_id: str
    name: str
    schema_type: str  # prompt / rag


class DatasetOut(BaseModel):
    id: str
    tenant_id: str
    project_id: str
    name: str
    schema_type: str
    latest_version_id: str | None


class DatasetVersionOut(BaseModel):
    id: str
    dataset_id: str
    version_label: str
    row_count: int
    schema_snapshot: dict
    validation_errors: list | None
    created_by: str


def _parse_jsonl(content: bytes, schema_type: str) -> tuple[list[dict], dict, list[str]]:
    """Parse JSONL content. Returns (rows, schema_snapshot, errors)."""
    rows = []
    errors = []
    required_fields = ["input"]
    if schema_type == "rag":
        required_fields.append("retrieval_context")

    lines = content.decode("utf-8").strip().split("\n")
    for i, line in enumerate(lines):
        try:
            row = json.loads(line)
            missing = [f for f in required_fields if f not in row]
            if missing:
                errors.append(f"Row {i+1}: missing required fields: {', '.join(missing)}")
            else:
                rows.append(row)
        except json.JSONDecodeError as e:
            errors.append(f"Row {i+1}: invalid JSON: {str(e)}")

    # Detect schema fields
    all_fields = set()
    for row in rows[:10]:
        all_fields.update(row.keys())
    schema_snapshot = {f: "present" for f in all_fields}

    return rows, schema_snapshot, errors[:50]


def _parse_csv(content: bytes, schema_type: str) -> tuple[list[dict], dict, list[str]]:
    """Parse CSV content with pipe-delimited arrays. Returns (rows, schema_snapshot, errors)."""
    rows = []
    errors = []
    required_fields = ["input"]
    if schema_type == "rag":
        required_fields.append("retrieval_context")

    text = content.decode("utf-8")
    reader = csv.DictReader(io.StringIO(text))
    for i, row in enumerate(reader):
        # Convert pipe-delimited arrays
        if "retrieval_context" in row and row["retrieval_context"]:
            row["retrieval_context"] = row["retrieval_context"].split("|")
        if "metadata" in row and row["metadata"]:
            try:
                row["metadata"] = json.loads(row["metadata"])
            except json.JSONDecodeError:
                errors.append(f"Row {i+1}: invalid metadata JSON")

        missing = [f for f in required_fields if f not in row or not row[f]]
        if missing:
            errors.append(f"Row {i+1}: missing required fields: {', '.join(missing)}")
        else:
            rows.append(row)

    all_fields = set()
    for row in rows[:10]:
        all_fields.update(row.keys())
    schema_snapshot = {f: "present" for f in all_fields}

    return rows, schema_snapshot, errors[:50]


@router.post("", response_model=DatasetOut, status_code=201)
def create_dataset(req: DatasetCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == uuid.UUID(req.project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    dataset = Dataset(
        tenant_id=project.tenant_id,
        project_id=uuid.UUID(req.project_id), name=req.name, schema_type=req.schema_type,
    )
    db.add(dataset)
    db.commit()
    db.refresh(dataset)
    return DatasetOut(
        id=str(dataset.id), tenant_id=str(dataset.tenant_id), project_id=str(dataset.project_id),
        name=dataset.name, schema_type=dataset.schema_type, latest_version_id=None,
    )


@router.get("", response_model=list[DatasetOut])
def list_datasets(project_id: str = Query(None), user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    query = db.query(Dataset)
    if project_id:
        project = require_project_access(uuid.UUID(project_id), user, db)
        query = query.filter(Dataset.project_id == project.id)
    elif user.role != "platform_admin":
        member_ids = db.query(ProjectMember.project_id).filter(ProjectMember.user_id == user.id).subquery()
        query = query.filter(Dataset.project_id.in_(member_ids))
    datasets = query.all()
    return [DatasetOut(
        id=str(d.id), tenant_id=str(d.tenant_id), project_id=str(d.project_id),
        name=d.name, schema_type=d.schema_type,
        latest_version_id=str(d.latest_version_id) if d.latest_version_id else None,
    ) for d in datasets]


@router.get("/{dataset_id}", response_model=DatasetOut)
def get_dataset(dataset_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    dataset = db.query(Dataset).filter(Dataset.id == uuid.UUID(dataset_id)).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    require_project_access(dataset.project_id, user, db)
    return DatasetOut(
        id=str(dataset.id), tenant_id=str(dataset.tenant_id), project_id=str(dataset.project_id),
        name=dataset.name, schema_type=dataset.schema_type,
        latest_version_id=str(dataset.latest_version_id) if dataset.latest_version_id else None,
    )


@router.post("/{dataset_id}/versions", response_model=DatasetVersionOut, status_code=201)
async def upload_version(
    dataset_id: str,
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    dataset = db.query(Dataset).filter(Dataset.id == uuid.UUID(dataset_id)).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")

    content = await file.read()
    filename = file.filename or "data.jsonl"

    # Parse based on format
    if filename.endswith(".csv"):
        rows, schema_snapshot, errors = _parse_csv(content, dataset.schema_type)
    else:
        rows, schema_snapshot, errors = _parse_jsonl(content, dataset.schema_type)

    if not rows:
        raise HTTPException(status_code=400, detail=f"No valid rows found. Errors: {errors[:5]}")

    # Determine version label
    existing = db.query(DatasetVersion).filter(DatasetVersion.dataset_id == dataset.id).count()
    version_label = f"v{existing + 1}"

    # Upload to MinIO
    minio_path = f"{dataset.tenant_id}/{dataset.project_id}/datasets/{dataset.id}/{version_label}.jsonl"
    # Re-serialize as JSONL for storage (normalize CSV to JSONL)
    jsonl_content = "\n".join(json.dumps(row, ensure_ascii=False) for row in rows).encode("utf-8")
    upload_file(minio_path, jsonl_content)

    # Create version record
    version = DatasetVersion(
        dataset_id=dataset.id,
        version_label=version_label,
        file_path=minio_path,
        row_count=len(rows),
        schema_snapshot=schema_snapshot,
        validation_errors=errors if errors else None,
        created_by=user.id,
    )
    db.add(version)
    dataset.latest_version_id = version.id
    db.commit()
    db.refresh(version)

    return DatasetVersionOut(
        id=str(version.id), dataset_id=str(version.dataset_id),
        version_label=version.version_label, row_count=version.row_count,
        schema_snapshot=version.schema_snapshot, validation_errors=version.validation_errors,
        created_by=str(version.created_by),
    )


@router.get("/{dataset_id}/versions", response_model=list[DatasetVersionOut])
def list_versions(dataset_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    versions = db.query(DatasetVersion).filter(DatasetVersion.dataset_id == uuid.UUID(dataset_id)).order_by(DatasetVersion.created_at).all()
    return [DatasetVersionOut(
        id=str(v.id), dataset_id=str(v.dataset_id), version_label=v.version_label,
        row_count=v.row_count, schema_snapshot=v.schema_snapshot,
        validation_errors=v.validation_errors, created_by=str(v.created_by),
    ) for v in versions]


@router.get("/versions/{version_id}/preview")
def preview_version(version_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    version = db.query(DatasetVersion).filter(DatasetVersion.id == uuid.UUID(version_id)).first()
    if not version:
        raise HTTPException(status_code=404, detail="Version not found")
    content = download_file(version.file_path)
    lines = content.decode("utf-8").strip().split("\n")[:10]
    preview = [json.loads(line) for line in lines]
    return {"preview": preview, "total_rows": version.row_count}


@router.delete("/{dataset_id}")
def delete_dataset(dataset_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    dataset = db.query(Dataset).filter(Dataset.id == uuid.UUID(dataset_id)).first()
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
    refs = db.query(EvaluationRun).filter(EvaluationRun.dataset_version_id.in_(
        db.query(DatasetVersion.id).filter(DatasetVersion.dataset_id == dataset.id).subquery()
    )).count()
    if refs > 0:
        raise HTTPException(status_code=409, detail="Cannot delete: dataset is referenced by evaluation runs")
    db.query(DatasetVersion).filter(DatasetVersion.dataset_id == dataset.id).delete()
    db.delete(dataset)
    db.commit()
    return {"status": "ok"}
