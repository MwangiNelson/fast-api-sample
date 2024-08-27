# tests/conftest.py

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.config import db as real_db, Base
from app.main import init_app
from decouple import config

# TEST_DATABASE_URL from env
TEST_DATABASE_URL = config("TEST_DATABASE_URL")

# New async engine and sessionmaker for testing
engine = create_async_engine(TEST_DATABASE_URL, future=True, echo=True)
TestingSessionLocal = async_sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=AsyncSession)

@pytest.fixture(scope="session")
async def db():
    """Setup the db and create all tables before running tests."""
    # Bind the testing engine to the real_db
    real_db.engine = engine
    real_db.session = TestingSessionLocal()

    # Creates all tables
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    
    yield real_db

    # Drops all tables after tests
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await real_db.session.close()
    await real_db.engine.dispose()

@pytest.fixture(scope="function")
async def session(db):
    """New database session for each test."""
    async for db_instance in db:
        async with db_instance.session() as session:
            yield session
            await session.rollback()

@pytest.fixture(scope="module")
def client():
    """Test client for making HTTP requests."""
    app = init_app()
    return TestClient(app)
