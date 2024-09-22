# tests/conftest.py

from unittest.mock import patch
from app.main import app
from app.repositories.auth_repository import JWTBearer, get_current_user, admin_role_required
from app.schemas import TokenDataSchema, UserRole
import pytest
from fastapi.security import HTTPAuthorizationCredentials
from fastapi import Depends
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.config import db as real_db, Base
from app.main import init_app
from decouple import config

# TEST_DATABASE_URL from env
TEST_DATABASE_URL = config("TEST_DATABASE_URL")

# New async engine and sessionmaker for testing
engine = create_async_engine(TEST_DATABASE_URL, future=True, echo=True)
TestingSessionLocal = async_sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=AsyncSession, expire_on_commit=False)

@pytest.fixture(scope="session")
async def db():
    """Setup the db and create all tables before running tests."""
    await real_db.init()
    # Bind the testing engine to the real_db
    real_db.engine = engine
    real_db.session = TestingSessionLocal()
    
    yield real_db

    # Drops all tables after tests
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)

    await real_db.session.close()
    await real_db.engine.dispose()

@pytest.fixture(scope="function")
async def session(db):
    """New database session for each test."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with TestingSessionLocal() as session:
        try:
            await session.begin()
            yield session
        finally:
            await session.rollback()
            await session.close()

@pytest.fixture(scope="module")
def client():
    """Test client for making HTTP requests."""
    app = init_app()
    return TestClient(app)

# Tests commit_rollback
@pytest.fixture
def user_data():
    return {
        "fname": "John",
        "lname": "Doe",
        "email": "mtsumijr@gmail.com",
        "password_hash": "securepassword123"
    }

# Tests register_route
@pytest.fixture
def new_user_data():
    return {
        "fname": "John",
        "lname": "Doe",
        "email": "mtsumijr@gmail.com",
        "password": "securepassword123"
    }


# Mock valid permissions for the corporate admin
valid_user_permissions = {
        "corporate": ["read_own", "update_own"],
        "corporate_documents": ["upload_own", "view_own", "approve_own", "reject_own"],
        "wallet": ["view_balance_own", "deposit_funds_own"],
        "billing": ["view_own", "update_billing_info_own"],
        "analytics": ["view_reports_own"],
        "user_management": ["create_own", "read_own", "update_own", "delete_own"]
    }
@pytest.fixture
def override_get_current_user():
    """
    Mocks the current user to be a corporate admin with valid permissions for testing.
    """
    def mock_get_current_user():
        return TokenDataSchema(
            email="admin@corporate.com",
            user_id=12345,
            role_name=UserRole.CORPORATE_ADMIN.value,
            permissions=valid_user_permissions
        )
    app.dependency_overrides[get_current_user] = mock_get_current_user
    yield
    app.dependency_overrides.clear()


@pytest.fixture
def override_admin_role_required():
    """
    Mocks the admin role check for testing by bypassing JWTBearer.
    """
    def mock_admin_role_required(token: str):
        # This mock assumes the user is an admin for testing purposes
        return True
    
    # Override the real `admin_role_required` with the mock function
    # app.dependency_overrides[admin_role_required] = mock_admin_role_required
    yield
    # app.dependency_overrides.clear()



# Mock JWT token payload to simulate a decoded token
mock_token_data = {
    'user_id': 1,
    'email': 'admin@corporate.com',
    'user_role': 'Admin',
}

@pytest.fixture
def mock_jwt_bearer():
    """
    Mocks the JWTBearer class for token extraction and validation, and skips JWT signature verification.
    """
    with patch("app.repositories.auth_repository.JWTBearer.__call__", return_value="mocked_token") as mock_call, \
         patch("app.repositories.auth_repository.JWTRepository.decode_token", return_value=mock_token_data), \
         patch("jose.jwt.decode", return_value=mock_token_data):  # Skip JWT signature verification
        yield mock_call


#mock_jwt but with a different user role
mock_token_data_corporate_admin = {
    'user_id': 12345,
    'email': 'admin@corporate.com',
    'user_role': 'CorporateAdmin',
}

@pytest.fixture
def mock_jwt_bearer_with_corporate_admin():
    """
    Mocks the JWTBearer class for token extraction and validation, and skips JWT signature verification.
    """
    with patch("app.repositories.auth_repository.JWTBearer.__call__", return_value="mocked_token") as mock_call, \
         patch("app.repositories.auth_repository.JWTRepository.decode_token", return_value=mock_token_data_corporate_admin), \
         patch("jose.jwt.decode", return_value=mock_token_data_corporate_admin):
        yield mock_call

    
