from datetime import datetime
from decouple import config
from passlib.context import CryptContext
from sqlalchemy import select
from app.models.user import User
from app.models.role import Role
from app.repositories.user_repository import UserRepo
from app.config import db, commit_rollback
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

# Password context for hashing the admin password
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Fetch credentials from environment variables
ADMIN_EMAIL = config("SENDER_EMAIL")
ADMIN_PASSWORD = config("SENDER_PASSWORD")

async def create_default_admin():
    """
    Creates a default admin user if one does not exist.
    Uses credentials from environment variables.
    """
    # Check if the admin role exists
    admin_role = await db.execute(select(Role).where(Role.role_name == "Admin"))
    admin_role = admin_role.scalar_one_or_none()

    if not admin_role:
        # Creating admin role with full permissions if it does not exist
        admin_role = Role(
            role_name="Admin",
            permissions={
                "users": ["create", "read", "update", "delete"],
                "roles": ["create", "read", "update", "delete"],
                "settings": ["read", "update"]
            }
        )
        db.add(admin_role)
        await commit_rollback()

    # Checking if the admin user already exists
    existing_admin = await UserRepo.get_by_email(ADMIN_EMAIL)
    if existing_admin:
        logger.info("Default admin user already exists.")
        return

    # Create a new admin user with the fetched role
    new_admin = User(
        fname="Default",
        lname="Admin",
        email=ADMIN_EMAIL,
        password_hash=pwd_context.hash(ADMIN_PASSWORD),
        role_id=admin_role.id,
        verified=True,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )

    # Add the new admin user to the database
    await UserRepo.create(new_admin)
    logger.info("Default admin user created.")
