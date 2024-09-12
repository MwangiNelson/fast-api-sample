import pytest
from sqlalchemy.sql.expression import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.role import Role
from app.utils.auth.permissions.permissions_loader import load_permissions
from app.utils.seeders.role_seeder import seed_roles

@pytest.mark.asyncio
async def test_seed_roles(session: AsyncSession, mocker):
    """
    Integration test for seeding roles based on permissions loaded from permissions.json.
    """
    async for session_instance in session:
        # Mock the database session used in the seeder function to ensure it uses the test session
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        # Seed roles in the database
        await seed_roles(session_instance)

        # Verify roles exist in the database
        roles_query = await session_instance.execute(select(Role))
        roles = roles_query.scalars().all()

        # Extract role names
        role_names = [role.role_name for role in roles]
        
        # Expected roles based on permissions.json
        expected_roles = ["RegularUser", "Admin", "CorporateAdmin"]

        # Check that all expected roles were seeded
        assert set(expected_roles).issubset(set(role_names)), "Not all roles were seeded correctly."

        # Optional: check if permissions are correctly loaded
        admin_role = next(role for role in roles if role.role_name == "Admin")
        assert "create" in admin_role.permissions["roles"], "Admin role permissions not correctly set."
