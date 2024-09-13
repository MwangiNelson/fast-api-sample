from datetime import datetime
from decouple import config
from passlib.context import CryptContext
from sqlalchemy import select
from app.models.user import User
from app.models.role import Role
from app.repositories.user_repository import UserRepo
from app.config import db, commit_rollback
from app.helpers.logging_config import get_logger
from app.utils.auth.hashing import hash_password
from app.utils.auth.permissions.permissions_loader import load_permissions

logger = get_logger(__name__)


# Fetch credentials from environment variables
ADMIN_EMAIL = config("ADMIN_EMAIL")
ADMIN_PASSWORD = config("ADMIN_PASSWORD")

async def create_default_admin():
    """
    Creates a default admin user if one does not exist.
    Uses credentials from environment variables.
    """
    # Check if the admin role exists
    admin_role = await db.execute(select(Role).where(Role.role_name == "Admin"))
    admin_role = admin_role.scalar_one_or_none()

    # Load permissions from the permissions.json file
    permissions = load_permissions()
    admin_permissions = permissions.get("Admin", {})

    if not admin_role:
        # Creating admin role with full permissions if it does not exist
        admin_role = Role(
            role_name="Admin",
            permissions=admin_permissions
        )
        db.add(admin_role)
        logger.warning("Admin role created.")
        await commit_rollback()
    logger.info("Admin role exists.")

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
        password_hash=hash_password(ADMIN_PASSWORD),
        role_id=admin_role.id,
        verified=True,
        created_at=datetime.utcnow(),
        updated_at=datetime.utcnow()
    )

    # Add the new admin user to the database
    await UserRepo.create(new_admin)
    logger.info("Default admin user created.")
