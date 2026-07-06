import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.project import Project
from app.schemas.project import ProjectCreate, ProjectResponse
from app.core.dependencies import get_current_user, get_org_membership

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=List[ProjectResponse])
def list_projects(
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_org_membership(org_id, current_user, db)
    return db.query(Project).filter(Project.org_id == org_id).all()


@router.post("", response_model=ProjectResponse)
def create_project(
    data: ProjectCreate,
    org_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_org_membership(org_id, current_user, db)
    # verify data.org_id matches route org_id
    if str(data.org_id) != org_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "BAD_REQUEST", "message": "org_id mismatch", "details": {}},
        )
    
    project = Project(
        id=uuid.uuid4(),
        name=data.name,
        description=data.description,
        org_id=data.org_id,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project
