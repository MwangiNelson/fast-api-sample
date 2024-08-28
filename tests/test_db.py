# tests/test_db.py

import pytest
from sqlalchemy import text, select
from app.config import Base, commit_rollback
from app.models.user import User
from unittest.mock import patch
from sqlalchemy.exc import OperationalError
from app.config import DatabaseSession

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
            tables_exist = await conn.run_sync(lambda conn: Base.metadata.tables.keys())
            assert len(tables_exist) > 0, "Tables should be created"

@pytest.mark.asyncio
async def test_commit_rollback(session):
    """Testing that commit and rollback work as expected."""
    async for session_instance in session:
        async with session_instance.begin():
            # Performing some database operation
            session_instance.add(User(name="Test"))
        
        # Trying to commit, it should pass without exception
        await commit_rollback()

        # Rollback should remove the changes
        async with session_instance.begin():
            session_instance.add(User(name="Test2"))
            await session_instance.rollback()
            result = await session_instance.execute(select(User).where(User.name == "Test2"))
            assert result.scalar() is None, "Rollback should remove changes"

@pytest.mark.asyncio
async def test_db_init_failure():
    """Testing that the database initialization fails gracefully."""
    with patch("app.config.create_async_engine") as mock_engine:
        mock_engine.side_effect = OperationalError("Simulated failure", {}, None)

        db = DatabaseSession()
        with pytest.raises(OperationalError):
            await db.init()
