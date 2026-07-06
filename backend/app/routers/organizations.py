import uuid
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.organization import Organization
from app.models.organization_membership import OrganizationMembership
from app.schemas.organization import OrganizationCreate, OrganizationUpdate, OrganizationResponse
from app.core.dependencies import get_current_user

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.get("", response_model=List[OrganizationResponse])
def list_organizations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    memberships = (
        db.query(OrganizationMembership)
        .filter(OrganizationMembership.user_id == current_user.id)
        .all()
    )
    if not memberships:
        return []
    
    org_ids = [m.org_id for m in memberships]
    orgs = db.query(Organization).filter(Organization.id.in_(org_ids)).all()
    
    # map role
    role_map = {m.org_id: m.role for m in memberships}
    
    results = []
    for org in orgs:
        # Pydantic will serialize this correctly via from_attributes and extra fields
        org_dict = {
            "id": org.id,
            "name": org.name,
            "slug": org.slug,
            "created_at": org.created_at,
            "role": role_map.get(org.id),
        }
        results.append(OrganizationResponse(**org_dict))
    
    return results


@router.post("", response_model=OrganizationResponse)
def create_organization(
    data: OrganizationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # check slug
    if db.query(Organization).filter(Organization.slug == data.slug).first():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "CONFLICT", "message": "Slug already in use", "details": {}},
        )
        
    org = Organization(id=uuid.uuid4(), name=data.name, slug=data.slug)
    db.add(org)
    db.flush()
    
    membership = OrganizationMembership(
        id=uuid.uuid4(),
        user_id=current_user.id,
        org_id=org.id,
        role="admin",
    )
    db.add(membership)
    db.commit()
    db.refresh(org)
    
    return OrganizationResponse(
        id=org.id, name=org.name, slug=org.slug, created_at=org.created_at, role="admin"
    )
