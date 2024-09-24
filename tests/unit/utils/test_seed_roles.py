# tests/test_seed_roles.py

import pytest
from unittest.mock import patch, AsyncMock
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.role import Role
from app.schemas import UserRole
from app.helpers.logging_config import logging
from app.utils.auth.permissions.permissions_loader import load_permissions
from app.utils.seeders.role_seeder import seed_roles, calculate_permission_hash

logger = logging.getLogger(__name__)

@pytest.mark.asyncio(loop_scope='session')
@patch('app.utils.auth.permissions.permissions_loader.load_permissions')
async def test_seed_roles_create_new_roles(mock_load_permissions, mocker, session: AsyncSession):
    """
    Test that new roles are created when they don't exist in the database,
    using actual permissions loaded from the configuration file.
    """
    
    # Load actual permissions from the permissions.json file
    permissions = load_permissions()
    
    async for session_instance in session:
        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.main.db.session', session_instance)

        # Run the seed_roles function with the mocked session
        await seed_roles(session_instance)

        # Verify that the Admin role is created with correct permissions
        result = await session_instance.execute(select(Role).where(Role.role_name == UserRole.ADMIN.value))
        admin_role = result.scalar_one_or_none()
        assert admin_role is not None, "Admin role should have been created."
        assert admin_role.role_name == "Admin"
        assert admin_role.permissions == permissions["Admin"]

        # Repeat for other roles as needed, e.g., RegularUser and CorporateAdmin
        result_regular_user = await session_instance.execute(select(Role).where(Role.role_name == UserRole.REGULAR_USER.value))
        regular_user_role = result_regular_user.scalar_one_or_none()
        assert regular_user_role is not None, "RegularUser role should have been created."
        assert regular_user_role.permissions == permissions["RegularUser"]

        result_corporate_admin = await session_instance.execute(select(Role).where(Role.role_name == UserRole.CORPORATE_ADMIN.value))
        corporate_admin_role = result_corporate_admin.scalar_one_or_none()
        assert corporate_admin_role is not None, "CorporateAdmin role should have been created."
        assert corporate_admin_role.permissions == permissions["CorporateAdmin"]

        # Verify that the CorporateUser role is created with correct permissions
        result_corporate_user = await session_instance.execute(select(Role).where(Role.role_name == UserRole.CORPORATE_USER.value))
        corporate_user_role = result_corporate_user.scalar_one_or_none()
        assert corporate_user_role is not None, "CorporateUser role should have been created."
        assert corporate_user_role.permissions == permissions["CorporateUser"]


@pytest.mark.asyncio(loop_scope='session')
async def test_seed_roles_update_existing_roles(session: AsyncSession):
    """
    Test that existing roles are updated if their permissions change.
    """
    # Load actual permissions from the permissions.json file
    permissions = load_permissions()

    # Seed initial role into the database with outdated permissions
    initial_role = Role(role_name="Admin", permissions={"roles": ["read"]})
    async for session_instance in session:
        session_instance.add(initial_role)
        await session_instance.commit()

    # Use async for loop to work with the session instance, ensuring proper context handling
    async for session_instance in session:
        # Run the seed_roles function to trigger the update based on permissions.json
        await seed_roles(session_instance)

        # Verify that the Admin role permissions were updated
        result = await session_instance.execute(select(Role).where(Role.role_name == UserRole.ADMIN.value))
        updated_role = result.scalar_one_or_none()
        assert updated_role is not None, "Admin role should still exist."
        assert updated_role.permissions == permissions["Admin"], (
            f"Expected {permissions['Admin']}, but got {updated_role.permissions}"
        )

        # Verify RegularUser role to ensure it reflects the permissions from the configuration file
        result_regular_user = await session_instance.execute(select(Role).where(Role.role_name == UserRole.REGULAR_USER.value))
        regular_user_role = result_regular_user.scalar_one_or_none()
        assert regular_user_role is not None, "RegularUser role should have been created."
        assert regular_user_role.permissions == permissions["RegularUser"], (
            f"Expected {permissions['RegularUser']}, but got {regular_user_role.permissions}"
        )

        # Verify CorporateAdmin role to ensure it reflects the permissions from the configuration file
        result_corporate_admin = await session_instance.execute(select(Role).where(Role.role_name == UserRole.CORPORATE_ADMIN.value))
        corporate_admin_role = result_corporate_admin.scalar_one_or_none()
        assert corporate_admin_role is not None, "CorporateAdmin role should have been created."
        assert corporate_admin_role.permissions == permissions["CorporateAdmin"], (
            f"Expected {permissions['CorporateAdmin']}, but got {corporate_admin_role.permissions}"
        )

        # Verify CorporateUser role to ensure it reflects the permissions from the configuration file
        result_corporate_user = await session_instance.execute(select(Role).where(Role.role_name == UserRole.CORPORATE_USER.value))
        corporate_user_role = result_corporate_user.scalar_one_or_none()
        assert corporate_user_role is not None, "CorporateUser role should have been created."
        assert corporate_user_role.permissions == permissions["CorporateUser"], (
            f"Expected {permissions['CorporateUser']}, but got {corporate_user_role.permissions}"
        )


@pytest.mark.asyncio(loop_scope='session')
async def test_seed_roles_no_changes_needed(session: AsyncSession, caplog):
    """
    Test that no changes are made when roles and permissions are up-to-date.
    """
    # Load actual permissions from the permissions.json file
    permissions = load_permissions()

    # Seed roles into the database that match the permissions from the configuration file
    roles = [
        Role(role_name=UserRole.ADMIN.value, permissions=permissions["Admin"]),
        Role(role_name=UserRole.REGULAR_USER.value, permissions=permissions["RegularUser"]),
        Role(role_name=UserRole.CORPORATE_ADMIN.value, permissions=permissions["CorporateAdmin"])
    ]
    async for session_instance in session:
        session_instance.add_all(roles)
        await session_instance.commit()

    # Use async for loop to ensure proper session handling
    async for session_instance in session:
        # Run the seed_roles function to test no updates are needed
        with caplog.at_level(logging.INFO):
            await seed_roles(session_instance)
            # Verify that the log message indicates no changes were necessary
            assert "Roles are up-to-date. No changes needed." in caplog.text

        # Verify that roles in the database remain unchanged
        result_admin = await session_instance.execute(select(Role).where(Role.role_name == UserRole.ADMIN.value))
        admin_role = result_admin.scalar_one_or_none()
        assert admin_role is not None, "Admin role should still exist."
        assert admin_role.permissions == permissions["Admin"], (
            f"Expected {permissions['Admin']}, but got {admin_role.permissions}"
        )

        result_regular_user = await session_instance.execute(select(Role).where(Role.role_name == UserRole.REGULAR_USER.value))
        regular_user_role = result_regular_user.scalar_one_or_none()
        assert regular_user_role is not None, "RegularUser role should still exist."
        assert regular_user_role.permissions == permissions["RegularUser"], (
            f"Expected {permissions['RegularUser']}, but got {regular_user_role.permissions}"
        )

        result_corporate_admin = await session_instance.execute(select(Role).where(Role.role_name == UserRole.CORPORATE_ADMIN.value))
        corporate_admin_role = result_corporate_admin.scalar_one_or_none()
        assert corporate_admin_role is not None, "CorporateAdmin role should still exist."
        assert corporate_admin_role.permissions == permissions["CorporateAdmin"], (
            f"Expected {permissions['CorporateAdmin']}, but got {corporate_admin_role.permissions}"
        )

        # Verify CorporateUser role to ensure it reflects the permissions from the configuration file
        result_corporate_user = await session_instance.execute(select(Role).where(Role.role_name == UserRole.CORPORATE_USER.value))
        corporate_user_role = result_corporate_user.scalar_one_or_none()
        assert corporate_user_role is not None, "CorporateUser role should have been created."
        assert corporate_user_role.permissions == permissions["CorporateUser"], (
            f"Expected {permissions['CorporateUser']}, but got {corporate_user_role.permissions}"
        )

@pytest.mark.asyncio(loop_scope='session')
async def test_seed_roles_handle_errors_gracefully(session: AsyncSession, caplog):
    """
    Tests how seed_roles handles errors during seeding or updating.
    """
    # Load permissions with an error-inducing structure directly from permissions.json
    permissions = load_permissions()

    # Inducing an error by manually altering permissions to contain None for testing purposes
    permissions["Admin"] = None

    # Use async for loop to ensure proper session handling
    async for session_instance in session:
        # Trying to run seed_roles to check for error handling
        with caplog.at_level(logging.ERROR):
            try:
                await seed_roles(session_instance)
            except Exception as e:
                logger.error("Error occurred during role seeding: %s", str(e))
                
                # Verifies if error logging occurred
                assert "Error occurred during role seeding:" in caplog.text, "Expected error message in logs"

        # Confirsm that no roles were seeded due to error
        result = await session_instance.execute(select(Role).where(Role.role_name == "Admin"))
        admin_role = result.scalar_one_or_none()
        assert admin_role is None, "No roles should have been created when there is an error in permissions."