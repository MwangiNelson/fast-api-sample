from sqlalchemy import select
from app.config import db, commit_rollback
from app.models.role import Role
from app.utils.permissions_loader import load_permissions

async def seed_roles():
    # Load permissions from configuration
    permissions = load_permissions()

    # Check if the roles already exist
    existing_roles = await db.execute(select(Role.role_name))
    existing_role_names = {role[0] for role in existing_roles.fetchall()}

    roles_to_add = []

    # Creates Admin role if it does not exist
    if "Admin" not in existing_role_names:
        admin_role = Role(role_name="Admin", permissions=permissions["Admin"])
        roles_to_add.append(admin_role)

    # Creates RegularUser role if it does not exist
    if "RegularUser" not in existing_role_names:
        regular_user_role = Role(role_name="RegularUser", permissions=permissions["RegularUser"])
        roles_to_add.append(regular_user_role)

    # Creates CorporateAdmin role if it does not exist
    if "CorporateAdmin" not in existing_role_names:
        corporate_admin_role = Role(role_name="CorporateAdmin", permissions=permissions["CorporateAdmin"])
        roles_to_add.append(corporate_admin_role)

    # If there are roles to add, add them to the database
    if roles_to_add:
        db.add_all(roles_to_add)
        await commit_rollback()
        print("Roles seeded successfully.")
    else:
        print("Roles are already seeded.")
