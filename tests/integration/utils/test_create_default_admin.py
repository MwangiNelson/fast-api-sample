import pytest
from unittest.mock import AsyncMock, patch
from sqlalchemy.sql.expression import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.user import User
from app.models.role import Role
from app.utils.seeders.create_default_admin import create_default_admin
from app.utils.auth.hashing import hash_password
from app.repositories.user_repository import UserRepo
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

@pytest.mark.asyncio
async def test_create_default_admin(session: AsyncSession, mocker):
    """
    Integration test for creating the default admin user.
    """
    async for session_instance in session:
        # Mock the database session to ensure it uses the test session
        mocker.patch('app.utils.seeders.create_default_admin.db.session', session_instance)

        # Call the create_default_admin function to test it
        logger.info("Creating default admin user in test...")
        await create_default_admin()
        logger.info("Default admin user created in test.")

        # Verify that the admin user is created in the database
        users_query = await session_instance.execute(select(User))
        users = users_query.scalars().all()
        logger.warning(f"Users: {users}")

        # Check if an admin user is created
        admin_user = next((user for user in users if user.email == "aly.mtsumi@revolution-analytics.co.ke"), None)
        assert admin_user is not None, "Admin user was not created."

        
        # Check the admin role was created and associated with the user
        roles_query = await session_instance.execute(select(Role))
        roles = roles_query.scalars().all()
        admin_role = next((role for role in roles if role.role_name == "Admin"), None)

        assert admin_role is not None, "Admin role was not created."
        assert admin_user.role_id == admin_role.id, "Admin user is not associated with the Admin role."
        assert "create" in admin_role.permissions["roles"], "Admin role permissions not correctly set."
