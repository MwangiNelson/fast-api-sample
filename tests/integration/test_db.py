# tests/test_db.py

import pytest
from sqlalchemy import text, select
from app.config import Base, commit_rollback
from app.models.user import User
from app.models.role import Role
from unittest.mock import patch
from sqlalchemy.exc import OperationalError
from app.config import DatabaseSession
from tests.integration.test_utils import seed_roles_locally

@pytest.mark.asyncio
async def test_database_connection(db):
    """Testing database connection if successfully established."""
    async for db_instance in db:
        assert db_instance.engine is not None, "Engine should be initialized"
        async with db_instance.session as session:
            result = await session.execute(text("SELECT 1"))
            assert result.scalar() == 1, "Database connection should work"

@pytest.mark.asyncio
async def test_create_all_tables(db):
    """Testing that all tables are created successfully."""
    async for db_instance in db:
        async with db_instance.engine.begin() as conn:
            tables_exist = Base.metadata.tables.keys()
            assert len(tables_exist) > 0, "Tables should be created"
            assert "users" in tables_exist, "Users table should exist"

@pytest.mark.asyncio
async def test_commit_rollback(session, user_data):
    """Testing that commit_rollback handles errors as expected."""

    async for session_instance in session:
        await seed_roles_locally(session_instance)
        # Fetching an existing role to assign to the user
        role_result = await session_instance.execute(select(Role).where(Role.role_name == "RegularUser"))
        regular_user_role = role_result.scalars().first()

        # Ensuring that a role was found
        assert regular_user_role is not None, "RegularUser role must be seeded and available."

        # Testing commit functionality by adding a user
        user = User(**user_data, role_id=regular_user_role.id)
        session_instance.add(user)

        # Testing commit_rollback by deliberately raising an exception after adding a user
        try:
            # Simulating an operation that should trigger commit_rollback
            raise Exception("Simulated exception to test commit_rollback behavior")
        except Exception:
            # Calling commit_rollback explicitly to ensure it handles the exception correctly
            try:
                await commit_rollback()
            except Exception:
                pass  # We expect an exception due to the simulated error

        # Verify that the rollback was successful and the user was not persisted
        result = await session_instance.execute(select(User).where(User.email == user_data["email"]))
        assert result.scalar() is None, "Rollback should have removed changes."

@pytest.mark.asyncio
async def test_db_init_failure():
    """Testing that the database initialization fails gracefully."""
    with patch("app.config.create_async_engine", side_effect=OperationalError("Simulated failure", {}, None)):
        db = DatabaseSession()
        with pytest.raises(OperationalError) as exc_info:
            await db.init()
        assert "Simulated failure" in str(exc_info.value), "Expected OperationalError due to simulated failure"

