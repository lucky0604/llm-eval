import asyncio
import io
import uuid

import pytest
from fastapi import BackgroundTasks, HTTPException, UploadFile

from app.api.datasets import DatasetCreate, create_dataset, get_dataset, upload_version
from app.api.evaluations import BasicEvaluationCreate, create_basic_evaluation, get_evaluation
from app.api.projects import ProjectCreate, create_project, get_project
from app.db import SessionLocal
from app.models.dataset import Dataset, DatasetVersion
from app.models.evaluation import EvaluationRun, SampleResult
from app.models.model_endpoint import ModelEndpoint
from app.models.project import Project
from app.models.user import ProjectMember, User


@pytest.fixture
def session():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def test_member_cannot_read_other_project_resources(session):
    admin = session.query(User).filter(User.role == "platform_admin").first()
    member = session.query(User).filter(User.role == "member").first()
    model = session.query(ModelEndpoint).filter(ModelEndpoint.status == "active").first()

    if not admin or not member or not model:
        pytest.skip("requires platform_admin user, member user, and active model endpoint")

    project = dataset = version = run = None
    try:
        created_project = create_project(
            ProjectCreate(
                name="pytest-access-project",
                key=f"pytest-{uuid.uuid4().hex[:8]}",
                description="pytest access",
            ),
            user=admin,
            db=session,
        )
        project = session.query(Project).filter(Project.id == uuid.UUID(created_project.id)).first()

        created_dataset = create_dataset(
            DatasetCreate(project_id=str(project.id), name="pytest-access-dataset", schema_type="prompt"),
            user=admin,
            db=session,
        )
        dataset = session.query(Dataset).filter(Dataset.id == uuid.UUID(created_dataset.id)).first()

        upload = UploadFile(filename="pytest.jsonl", file=io.BytesIO(b'{"input":"hello"}\n'))
        version_out = asyncio.run(upload_version(str(dataset.id), upload, user=admin, db=session))
        version = session.query(DatasetVersion).filter(DatasetVersion.id == uuid.UUID(version_out.id)).first()

        run_out = create_basic_evaluation(
            BasicEvaluationCreate(project_id=str(project.id), target_id=str(model.id), dataset_version_id=str(version.id)),
            background_tasks=BackgroundTasks(),
            user=admin,
            db=session,
        )
        run = session.query(EvaluationRun).filter(EvaluationRun.id == uuid.UUID(run_out.id)).first()

        with pytest.raises(HTTPException) as project_exc:
            get_project(str(project.id), user=member, db=session)
        assert project_exc.value.status_code == 403

        with pytest.raises(HTTPException) as dataset_exc:
            get_dataset(str(dataset.id), user=member, db=session)
        assert dataset_exc.value.status_code == 403

        with pytest.raises(HTTPException) as run_exc:
            get_evaluation(str(run.id), user=member, db=session)
        assert run_exc.value.status_code == 403
    finally:
        if run is not None:
            session.query(SampleResult).filter(SampleResult.run_id == run.id).delete()
            session.delete(run)
            session.commit()
        if version is not None:
            session.delete(version)
            session.commit()
        if dataset is not None:
            session.delete(dataset)
            session.commit()
        if project is not None:
            session.query(ProjectMember).filter(ProjectMember.project_id == project.id).delete()
            session.delete(project)
            session.commit()
