import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.db import get_db
from app.models.project import Project
from app.models.user import User, ProjectMember
from app.utils.auth import get_current_user, require_platform_admin

router = APIRouter()


class ProjectCreate(BaseModel):
    tenant_id: str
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
def create_project(req: ProjectCreate, admin: User = Depends(require_platform_admin), db: Session = Depends(get_db)):
    project = Project(tenant_id=uuid.UUID(req.tenant_id), name=req.name, key=req.key, description=req.description)
    db.add(project)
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
    project = db.query(Project).filter(Project.id == uuid.UUID(project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return ProjectOut(id=str(project.id), tenant_id=str(project.tenant_id), name=project.name, key=project.key, description=project.description)


@router.post("/{project_id}/members", status_code=201)
def add_member(project_id: str, req: MemberAdd, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = db.query(Project).filter(Project.id == uuid.UUID(project_id)).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    # Check permission: platform_admin or project_admin of this project
    if user.role != "platform_admin":
        membership = db.query(ProjectMember).filter(
            ProjectMember.project_id == project.id,
            ProjectMember.user_id == user.id,
            ProjectMember.role == "project_admin",
        ).first()
        if not membership:
            raise HTTPException(status_code=403, detail="Project admin required")
    member = ProjectMember(project_id=project.id, user_id=uuid.UUID(req.user_id), role=req.role)
    db.add(member)
    db.commit()
    return {"status": "ok"}
