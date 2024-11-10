# tests/conftest.py

import uuid
from sqlalchemy import text
from app.main import app
from app.repositories.auth_repository import get_current_user
from app.schemas import TokenDataSchema, UserRole
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from app.config import db as real_db, Base
from app.main import init_app
from decouple import config
from unittest.mock import patch
from app.repositories.auth_repository import role_permission_required


from app.utils.auth.hashing import hash_password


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
        "email": "mtsumijr1@gmail.com",
        "password": "securepassword123"
    }

@pytest.fixture
def create_user(new_user_data):
    """Fixture to create a user of a specific role using a provided session."""
    async def _create_user(session, role_name: str, email: str = None, password: str = "password123", corporate: bool = False, corporate_id: int = None, verified: bool = True, is_blocked: bool = False):
        hashed_password = hash_password(password)

        # Ensure the required role exists
        role_query = text("SELECT id FROM roles WHERE role_name = :role_name")
        result = await session.execute(role_query, {"role_name": role_name})
        role = result.scalar()
        
        if not role:
            raise ValueError(f"Role '{role_name}' must exist in the roles table before creating the user.")

        # Copy the base user data to avoid modifying the fixture data
        user_data = new_user_data.copy()
        user_data.update({
            "email": email if email else new_user_data["email"],
            "password_hash": hashed_password,
            "role_id": role,
            "verified": verified,
            "is_blocked": is_blocked
        })

        if corporate:
            if corporate_id is None:
                raise ValueError("Corporate entity must exist in the corporates table before creating a corporate user.")
            user_data["corporate_id"] = corporate_id

        # Insert the user into the database
        # Remove corporate_id from the data if it is not needed (e.g., for non-corporate users)
        insert_query = """
            INSERT INTO users (fname, lname, email, password_hash, role_id, verified{corporate_field}, is_blocked)
            VALUES (:fname, :lname, :email, :password_hash, :role_id, :verified{corporate_value}, :is_blocked)
        """

        if corporate:
            # Include corporate_id only for corporate users
            corporate_field = ", corporate_id"
            corporate_value = ", :corporate_id"
        else:
            corporate_field = ""
            corporate_value = ""

        final_query = text(insert_query.format(corporate_field=corporate_field, corporate_value=corporate_value))

        # Prepare the parameters for the query; include corporate_id only if applicable
        user_data_to_insert = user_data.copy()
        if not corporate:
            user_data_to_insert.pop("corporate_id", None)

        await session.execute(final_query, user_data_to_insert)
        await session.commit()

        return user_data

    return _create_user




@pytest.fixture
def create_corporate():
    async def _setup_corporate(session, corporate_name: str = None):
        """Fixture to seed a corporate entity and return its ID."""
        # Use the provided name or fall back to a default
        name = corporate_name or f"Test Corporate {uuid.uuid4()}"

        corporate_data = {
            "corporate_name": name,
            "corporate_address": "123 Corporate Lane",
            "verification_status": "approved"
        }

        # Insert the corporate entity
        insert_query = text("""
            INSERT INTO corporates (corporate_name, corporate_address, verification_status)
            VALUES (:corporate_name, :corporate_address, :verification_status)
        """)
        await session.execute(insert_query, corporate_data)
        await session.commit()

        # Fetch the ID of the newly created corporate
        select_query = text("SELECT id FROM corporates WHERE corporate_name = :corporate_name")
        result = await session.execute(select_query, {"corporate_name": corporate_data["corporate_name"]})
        corporate_id = result.scalar()

        return corporate_id

    return _setup_corporate




# Mock valid permissions for the corporate admin
valid_user_permissions = {
    "corporate": ["read_own", "update_own"],
    "corporate_documents": ["upload_own", "view_own", "update_own", "delete_own"],
    "wallet": ["view_balance_own", "deposit_funds_own"],
    "billing": ["view_own", "update_billing_info_own", "delete_billing_info_own", "create_billing_info_own"],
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
            corporate_id=1,
            permissions=valid_user_permissions
        )
    app.dependency_overrides[get_current_user] = mock_get_current_user
    yield
    app.dependency_overrides.clear()

# Mock JWT token payload to simulate a decoded token
mock_token_data = {
    'user_id': 1,
    'email': 'admin@corporate.com',
    'user_role': 'Admin',
}


#override_get_current_user but with a different user role
@pytest.fixture
def override_get_current_user_regular_user():
    """
    Mocks the current user to be a regular user with valid permissions for testing.
    """
    def mock_get_current_user():
        return TokenDataSchema(
            email="regular@gmail.com",
            user_id= 152,
            role_name=UserRole.REGULAR_USER.value,
            permissions=valid_user_permissions,
            is_blocked=False
        )
    app.dependency_overrides[get_current_user] = mock_get_current_user
    yield
    app.dependency_overrides.clear()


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
    'corporate_id': 1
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

@pytest.fixture
def mock_role_permission_required():
    """
    Mocks the role_permission_required decorator to bypass permission checks during testing.
    """
    def mock_decorator(allowed_roles, category, required_permission):
        def decorator(func):
            async def wrapper(*args, **kwargs):
                # Directly call the function without permission checks
                return await func(*args, **kwargs)
            return wrapper
        return decorator

    with patch('app.repositories.auth_repository.role_permission_required', mock_decorator):
        yield