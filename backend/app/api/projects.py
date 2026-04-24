import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.db import get_db
from app.models.project import Project
from app.models.user import User, ProjectMember
from app.utils.tenant import resolve_tenant_id_for_new_project
from app.utils.project_access import require_project_access, require_project_admin
from app.utils.auth import get_current_user, require_platform_admin

router = APIRouter()


class ProjectCreate(BaseModel):
    name: str
    key: str
    description: str | None = None


class ProjectOut(BaseModel):
    id: str
    tenant_id: str
    name: str
    key: str
    description: str | None


class MemberAdd(BaseModel):
    user_id: str
    role: str  # project_admin / member


@router.post("", response_model=ProjectOut, status_code=201)
def create_project(req: ProjectCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tenant_id = resolve_tenant_id_for_new_project(user, db)
    project = Project(tenant_id=tenant_id, name=req.name, key=req.key, description=req.description)
    db.add(project)
    db.flush()  # get project.id before creating member
    member = ProjectMember(project_id=project.id, user_id=user.id, role="project_admin")
    db.add(member)
    db.commit()
    db.refresh(project)
    return ProjectOut(id=str(project.id), tenant_id=str(project.tenant_id), name=project.name, key=project.key, description=project.description)


@router.get("", response_model=list[ProjectOut])
def list_projects(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.role == "platform_admin":
        projects = db.query(Project).all()
    else:
        member_ids = db.query(ProjectMember.project_id).filter(ProjectMember.user_id == user.id).subquery()
        projects = db.query(Project).filter(Project.id.in_(member_ids)).all()
    return [ProjectOut(id=str(p.id), tenant_id=str(p.tenant_id), name=p.name, key=p.key, description=p.description) for p in projects]


@router.get("/{project_id}", response_model=ProjectOut)
def get_project(project_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = require_project_access(uuid.UUID(project_id), user, db)
    return ProjectOut(id=str(project.id), tenant_id=str(project.tenant_id), name=project.name, key=project.key, description=project.description)


@router.post("/{project_id}/members", status_code=201)
def add_member(project_id: str, req: MemberAdd, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = require_project_admin(uuid.UUID(project_id), user, db)
    member = ProjectMember(project_id=project.id, user_id=uuid.UUID(req.user_id), role=req.role)
    db.add(member)
    db.commit()
    return {"status": "ok"}
