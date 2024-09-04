# seeder.py
import logging
from sqlalchemy import select
from app.config import db, commit_rollback
from app.models.role import Role
from app.utils.permissions_loader import load_permissions
from app.enums.roles_enum import UserRole

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def seed_roles():
    # Load permissions from configuration
    permissions = load_permissions()

    # Check if the roles already exist
    existing_roles = await db.execute(select(Role.role_name))
    existing_role_names = {role[0] for role in existing_roles.fetchall()}

    roles_to_add = []

    # Creates Admin role if it does not exist
    if UserRole.ADMIN.value not in existing_role_names:
        admin_role = Role(role_name=UserRole.ADMIN.value, permissions=permissions["Admin"])
        roles_to_add.append(admin_role)

    # Creates RegularUser role if it does not exist
    if UserRole.REGULAR_USER.value not in existing_role_names:
        regular_user_role = Role(role_name=UserRole.REGULAR_USER.value, permissions=permissions["RegularUser"])
        roles_to_add.append(regular_user_role)

    # Creates CorporateAdmin role if it does not exist
    if UserRole.CORPORATE_ADMIN.value not in existing_role_names:
        corporate_admin_role = Role(role_name=UserRole.CORPORATE_ADMIN.value, permissions=permissions["CorporateAdmin"])
        roles_to_add.append(corporate_admin_role)

    # If there are roles to add, add them to the database
    if roles_to_add:
        db.add_all(roles_to_add)
        await commit_rollback()
        logger.info("Roles seeded successfully.")
    else:
        logger.info("Roles already exist. No need to seed.")
