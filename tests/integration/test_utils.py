# tests/test_utils.py

from sqlalchemy import select, text
from app.models.role import Role
from app.models.user import User

async def create_admin_locally(session):
    """
    Localized function to create an admin user for testing purposes.
    This ensures the admin is created using the same session context as the tests.
    """
    # Check if the Admin role exists
    role_result = await session.execute(select(Role).where(Role.role_name == "Admin"))
    admin_role = role_result.scalars().first()

    if admin_role is None:
        # If the Admin role does not exist, create it first
        admin_role = Role(role_name="Admin", permissions={})
        session.add(admin_role)
        await session.commit()

    # Check if the admin user exists
    admin_result = await session.execute(select(User).where(User.email == "mtsumijr@gmail.com"))
    existing_admin = admin_result.scalars().first()

    if existing_admin is None:
        # Create a new admin user if not exists
        admin_user = User(
            fname="Admin",
            lname="User",
            email="alymtsumi@gmail.com",
            password_hash="securepassword",  # Use a hashed password in practice
            role_id=admin_role.id,
            verified=True
        )
        session.add(admin_user)
        await session.commit()
        print("Admin user created successfully.")
    else:
        print("Admin user already exists.")


async def seed_roles_locally(session):
    """
    Localized seeding function for roles to be used in tests.
    This function adds roles necessary for testing purposes, independent of global seeding logic.
    It checks if the roles are already present and only adds missing roles.
    """
    # Fetch existing role names to avoid duplication
    existing_roles = await session.execute(select(Role.role_name))
    existing_role_names = {role[0] for role in existing_roles.fetchall()}

    roles_to_add = []

    # Add roles required for tests if not already present
    if "RegularUser" not in existing_role_names:
        regular_user_role = Role(role_name="RegularUser", permissions={})
        roles_to_add.append(regular_user_role)

    if "Admin" not in existing_role_names:
        admin_role = Role(role_name="Admin", permissions={})
        roles_to_add.append(admin_role)

    # Add roles to session and commit if there are new roles to add
    if roles_to_add:
        session.add_all(roles_to_add)
        await session.commit()

    # Verify that roles were added successfully
    final_roles = await session.execute(select(Role.role_name))
    final_role_names = {role[0] for role in final_roles.fetchall()}

    # Check if the required roles are seeded correctly
    missing_roles = {"RegularUser", "Admin"} - final_role_names
    if missing_roles:
        raise Exception(f"Failed to seed roles: {', '.join(missing_roles)}")
    else:
        print("Roles seeded successfully.")


async def seed_subscription_types(session):
    """Seed subscription types into the database."""
    subscription_types = [
        {"name": "FREE", "amount": 0, "duration_in_days": 30, "restriction_statement": '{}', "is_corporate": False, "is_active": True},
        {"name": "BASIC", "amount": 10, "duration_in_days": 30, "restriction_statement": '{}', "is_corporate": False, "is_active": True},
        {"name": "PREMIUM", "amount": 20, "duration_in_days": 30, "restriction_statement": '{}', "is_corporate": False, "is_active": True}
    ]
    for sub_type in subscription_types:
        insert_query = text("""
            INSERT INTO subscription_types (name, amount, duration_in_days, restriction_statement, is_corporate, is_active)
            VALUES (:name, :amount, :duration_in_days, :restriction_statement, :is_corporate, :is_active)
            ON DUPLICATE KEY UPDATE id=id
        """)
        await session.execute(insert_query, sub_type)
    await session.commit()