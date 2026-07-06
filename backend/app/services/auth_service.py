import uuid
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.user import User
from app.models.organization import Organization
from app.models.organization_membership import OrganizationMembership
from app.models.enums import UserRole
from app.core.security import hash_password, verify_password, create_access_token, create_refresh_token, decode_token
from app.schemas.auth import TokenResponse


class AuthService:

    @staticmethod
    def register(db: Session, email: str, password: str, full_name: str) -> TokenResponse:
        # Check duplicate email
        if db.query(User).filter(User.email == email).first():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "CONFLICT", "message": "Email already registered", "details": {}},
            )

        user = User(
            id=uuid.uuid4(),
            email=email,
            hashed_password=hash_password(password),
            full_name=full_name,
            is_active=True,
        )
        db.add(user)
        db.flush()

        # Create a personal org for the user
        slug = email.split("@")[0].lower().replace(".", "-") + "-" + str(uuid.uuid4())[:8]
        org = Organization(id=uuid.uuid4(), name=f"{full_name}'s Organization", slug=slug)
        db.add(org)
        db.flush()

        membership = OrganizationMembership(
            id=uuid.uuid4(),
            user_id=user.id,
            org_id=org.id,
            role=UserRole.admin,
        )
        db.add(membership)
        db.commit()
        db.refresh(user)

        access_token = create_access_token({"sub": str(user.id)})
        refresh_token = create_refresh_token(str(user.id))
        return TokenResponse(access_token=access_token, refresh_token=refresh_token)

    @staticmethod
    def login(db: Session, email: str, password: str) -> TokenResponse:
        user = db.query(User).filter(User.email == email).first()
        if not user or not verify_password(password, user.hashed_password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"code": "INVALID_CREDENTIALS", "message": "Incorrect email or password", "details": {}},
            )
        if not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"code": "INACTIVE_USER", "message": "Account is inactive", "details": {}},
            )
        access_token = create_access_token({"sub": str(user.id)})
        refresh_token = create_refresh_token(str(user.id))
        return TokenResponse(access_token=access_token, refresh_token=refresh_token)

    @staticmethod
    def refresh_token(db: Session, refresh_token: str) -> dict:
        payload = decode_token(refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"code": "INVALID_TOKEN", "message": "Invalid refresh token", "details": {}},
            )
        user_id = payload.get("sub")
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail={"code": "INVALID_TOKEN", "message": "User not found", "details": {}},
            )
        access_token = create_access_token({"sub": str(user.id)})
        return {"access_token": access_token, "token_type": "bearer"}
