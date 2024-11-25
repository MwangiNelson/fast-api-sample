from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import db, commit_rollback
from app.models.role import Role
from app.utils.auth.permissions.permissions_loader import load_permissions
from app.helpers.logging_config import logging
from app.schemas import UserRole
import hashlib
import json

logger = logging.getLogger(__name__)

def calculate_permission_hash(permissions):
    """
    Calculate a hash for the permissions to easily compare changes.
    
    Args:
        permissions (dict): The permissions dictionary.

    Returns:
        str: A hash representation of the permissions.
    """
    permissions_str = json.dumps(permissions, sort_keys=True)
    return hashlib.sha256(permissions_str.encode()).hexdigest()

async def seed_roles(session: AsyncSession):
    # Loads permissions from configuration file, permissions.json
    permissions = load_permissions()

    # Fetches existing roles and their permissions
    existing_roles_query = await session.execute(select(Role.role_name, Role.permissions))
    existing_roles = {role[0]: role[1] for role in existing_roles_query.fetchall()}

    # Define roles and their permissions
    roles_definition = {
        UserRole.ADMIN.value: permissions["Admin"],
        UserRole.REGULAR_USER.value: permissions["RegularUser"],
        UserRole.CORPORATE_ADMIN.value: permissions["CorporateAdmin"],
        UserRole.CORPORATE_USER.value: permissions["CorporateUser"]
    }

    roles_to_add = []
    roles_to_update = []

    # Compares existing roles and decide on additions or updates
    for role_name, permission_set in roles_definition.items():
        permission_hash = calculate_permission_hash(permission_set)
        if role_name not in existing_roles:
            # Adds new role if it doesn't exist
            new_role = Role(role_name=role_name, permissions=permission_set)
            roles_to_add.append(new_role)
        else:
            # Checks if permissions have changed using hash comparison
            existing_permissions_hash = calculate_permission_hash(existing_roles[role_name])
            if existing_permissions_hash != permission_hash:
                roles_to_update.append((role_name, permission_set))

    # Batch add new roles
    if roles_to_add:
        session.add_all(roles_to_add)

    # Batch update roles within a single transaction
    if roles_to_update:
        for role_name, permission_set in roles_to_update:
            await session.execute(
                update(Role)
                .where(Role.role_name == role_name)
                .values(permissions=permission_set)
            )

    # Commit once for all changes
    if roles_to_add or roles_to_update:
        await commit_rollback()
        logger.info("Roles seeded and updated successfully.")
    else:
        logger.info("Roles are up-to-date. No changes needed.")

