import sys
from sqlalchemy.orm import Session
from app.database import SessionLocal
from app.models.user import User
from app.models.organization import Organization
from app.models.organization_membership import OrganizationMembership
from app.models.project import Project
from app.models.queue import Queue
from app.models.enums import UserRole
from app.core.security import hash_password

def seed_db():
    db = SessionLocal()
    try:
        # Check if user already exists
        user = db.query(User).filter(User.email == "admin@example.com").first()
        if not user:
            print("Creating admin user...")
            user = User(
                email="admin@example.com",
                hashed_password=hash_password("password123"),
                full_name="Admin User",
                is_active=True
            )
            db.add(user)
            db.commit()
            db.refresh(user)

        # Create org
        org = db.query(Organization).filter(Organization.slug == "default-org").first()
        if not org:
            print("Creating default organization...")
            org = Organization(
                name="Default Organization",
                slug="default-org"
            )
            db.add(org)
            db.commit()
            db.refresh(org)

            # Add user to org
            membership = OrganizationMembership(
                user_id=user.id,
                org_id=org.id,
                role=UserRole.admin
            )
            db.add(membership)
            db.commit()

        # Create project
        project = db.query(Project).filter(Project.name == "Default Project").first()
        if not project:
            print("Creating default project...")
            project = Project(
                name="Default Project",
                description="The default initial project",
                org_id=org.id
            )
            db.add(project)
            db.commit()
            db.refresh(project)
            
            # Create a default queue
            queue = Queue(
                name="default-queue",
                project_id=project.id,
                priority=10,
                concurrency_limit=5
            )
            db.add(queue)
            db.commit()

        print("Database seeded successfully!")
        print("Login with:")
        print("Email: admin@example.com")
        print("Password: password123")
    except Exception as e:
        print(f"Error seeding database: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_db()
