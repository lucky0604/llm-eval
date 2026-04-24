import uuid
from sqlalchemy.orm import Session
from fastapi import HTTPException


def require_project_access(project_id: uuid.UUID, user, db: Session):
    from app.models.project import Project
    from app.models.user import ProjectMember

    project = db.query(Project).filter(Project.id == project_id).first()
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


def require_project_admin(project_id: uuid.UUID, user, db: Session):
    from app.models.project import Project
    from app.models.user import ProjectMember

    project = db.query(Project).filter(Project.id == project_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    if user.role == "platform_admin":
        return project

    membership = db.query(ProjectMember).filter(
        ProjectMember.project_id == project.id,
        ProjectMember.user_id == user.id,
        ProjectMember.role == "project_admin",
    ).first()
    if not membership:
        raise HTTPException(status_code=403, detail="Project admin required")

    return project
