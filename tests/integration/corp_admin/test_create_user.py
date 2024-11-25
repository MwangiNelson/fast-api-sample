import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from app.main import app
from app.helpers.logging_config import get_logger
from app.models.role import Role
from app.repositories.user_repository import UserRepo
from app.repositories.corporate_repository import CorporateRepo
from app.schemas import UserRole
from tests.integration.test_utils import insert_mock_corporate_and_user, seed_roles_locally

logger = get_logger(__name__)


@pytest.mark.asyncio(loop_scope='session')
async def test_create_corporate_user_success(override_get_current_user, mocker, session):
    """
    Test successfully creating a corporate user.
    """
    async for session_instance in session:
        # Insert the mock corporate and user into the test database
        await insert_mock_corporate_and_user(session_instance)
        mocker.patch('app.controllers.corporate.corporate_user_controller.db.session', session_instance)
        # Mock the user validation and email sending
        mocker.patch('app.controllers.corporate.corporate_user_controller.validate_email', return_value=True)
        mocker.patch('app.controllers.corporate.corporate_user_controller.send_confirmation_email', return_value=None)

        # Mock UserRepo.get_by_id to return a mock object for the user
        mock_user = mocker.Mock()
        mock_user.id = 12345
        mock_user.fname = "Admin"
        mock_user.lname = "Corporate"
        mock_user.email = "admin@corporate.com"
        mock_user.corporate_id = 1
        mocker.patch('app.repositories.user_repository.UserRepo.get_by_id', return_value=mock_user)

        # Mock CorporateRepo.get_by_id to return the inserted corporate entity
        mock_corporate = mocker.Mock()
        mock_corporate.id = 1
        mock_corporate.corporate_name = "Corporate Example Ltd"
        mock_corporate.corporate_address = "123 Corporate Lane, Corporate City"
        mocker.patch('app.repositories.corporate_repository.CorporateRepo.get_by_id', return_value=mock_corporate)

        # Fetch the actual CorporateUser role from the database
        result = await session_instance.execute(select(Role).where(Role.role_name == "CorporateUser"))
        role = result.scalar_one()

        # Mock fetch_role_by_name to return the actual role from the database
        mocker.patch('app.controllers.corporate.corporate_user_controller.fetch_role_by_name', return_value=role)

        # Perform the request with valid data
        payload = {
            "fname": "John",
            "lname": "Doe",
            "email": "john.doe@example.com",
            "corporate_id": 1,
        }

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("corporate-admin/corporate-users", json=payload)

        # Assertions
        logger.info(response.json())
        assert response.status_code == 201, f"Expected 201, got {response.status_code}"
        response_json = response.json()
        assert response_json["status"] == "success"
        assert response_json["message"] == "Corporate user created successfully."
        assert "data" in response_json
        assert response_json["data"]["email"] == payload["email"]


@pytest.mark.asyncio(loop_scope='session')
async def test_create_corporate_user_validation_error(override_get_current_user, mocker, session):
    """
    Test creating a corporate user with missing fields.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Perform the request with missing required fields
        payload = {
            "lname": "Doe"  # Missing fname and email
        }

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("corporate-admin/corporate-users", json=payload)

        # Assertions for validation error
        assert response.status_code == 422, f"Expected 422, got {response.status_code}"
        response_json = response.json()
        assert "detail" in response_json, "Expected validation error details."
        assert response_json["detail"][0]["msg"] == "Field required"

@pytest.mark.asyncio(loop_scope='session')
async def test_create_corporate_user_invalid_email(override_get_current_user, mocker, session):
    """
    Test creating a corporate user with an invalid email format.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Mock email validation failure
        mocker.patch('app.utils.auth.user_utils.validate_email', return_value=False)

        # Perform the request with invalid email
        payload = {
            "fname": "John",
            "lname": "Doe",
            "email": "invalid-email-format"
        }

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("corporate-admin/corporate-users", json=payload)

        # Assertions for invalid email error
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        response_json = response.json()
        assert response_json["status"] == "error"
        assert response_json["message"] == "Invalid email format"

@pytest.mark.asyncio(loop_scope='session')
async def test_create_corporate_user_duplicate_email(override_get_current_user, mocker, session):
    """
    Test creating a corporate user with an email that already exists.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Mock email validation success
        mocker.patch('app.utils.auth.user_utils.validate_email', return_value=True)

        # Mock existing user with the same email
        mocker.patch('app.repositories.user_repository.UserRepo.get_by_email', return_value=True)

        # Perform the request with duplicate email
        payload = {
            "fname": "John",
            "lname": "Doe",
            "email": "existing.email@gmail.com"
        }

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("corporate-admin/corporate-users", json=payload)

        # Assertions for duplicate email error
        assert response.status_code == 409, f"Expected 409, got {response.status_code}"
        response_json = response.json()
        assert response_json["status"] == "error"
        assert response_json["message"] == "Email already exists"

@pytest.mark.asyncio(loop_scope='session')
async def test_create_corporate_user_corporate_not_found(override_get_current_user, mocker, session):
    """
    Test creating a corporate user when the corporate is not found.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Mock user fetch
        mocker.patch('app.repositories.corporate_repository.CorporateRepo.get_by_id', return_value=None)

        # Perform the request with valid data
        payload = {
            "fname": "John",
            "lname": "Doe",
            "email": "mtsumijr@gmail.com"
        }

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("corporate-admin/corporate-users", json=payload)

        # Assertions for corporate not found error
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        response_json = response.json()
        logger.debug(response_json)
        assert response_json["status"] == "error"
        assert response_json["message"] == "Corporate not found."

@pytest.mark.asyncio(loop_scope='session')
async def test_create_corporate_user_database_error(override_get_current_user, mocker, session):
    """
    Test creating a corporate user when a database error occurs.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Mock email validation success
        mocker.patch('app.utils.auth.user_utils.validate_email', return_value=True)

        # Mock database failure during user creation
        mocker.patch('app.repositories.user_repository.UserRepo.create', side_effect=SQLAlchemyError)

        # Perform the request with valid data
        payload = {
            "fname": "John",
            "lname": "Doe",
            "email": "mtsumijr@gmail.com"
        }

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("corporate-admin/corporate-users", json=payload)

        # Assertions for database error
        assert response.status_code == 500, f"Expected 500, got {response.status_code}"
        response_json = response.json()
        assert response_json["status"] == "error"
        assert response_json["message"] == "A database error occurred during registration."
