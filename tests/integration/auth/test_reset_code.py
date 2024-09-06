import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from sqlalchemy import text
from tests.integration.test_utils import seed_roles_locally, create_admin_locally, seed_subscription_types
from app.repositories.user_repository import UserRepo
from unittest.mock import patch
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)


@pytest.mark.asyncio(loop_scope='session')
async def test_reset_code_successful(session, mocker):
    # Setup: Seed roles, create a verified user, and other required setup
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)

        # Add a verified test user to the database
        new_user = {
            "fname": "Test",
            "lname": "User",
            "email": "verifieduser@example.com",
            "password_hash": "fakehashedpassword",  # Use actual hash in real tests
            "role_id": 1,
            "verified": True
        }
        insert_query = text("""
            INSERT INTO users (fname, lname, email, password_hash, role_id, verified)
            VALUES (:fname, :lname, :email, :password_hash, :role_id, :verified)
        """)
        await session_instance.execute(insert_query, new_user)
        await session_instance.commit()

        # Mock the email sending function to avoid actual email sending
        mocker.patch('app.controllers.auth_controller.send_reset_code_email', return_value=None)

        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.controllers.auth_controller.db.session', session_instance)

        # Perform reset code request
        reset_code_data = {
            "email": "verifieduser@example.com"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("auth/reset-code", json=reset_code_data)
            logger.debug("Response: %s", response.json())

        # Assertions
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        response_json = response.json()
        assert response_json["status"] == "success", f"Expected 'success', got {response_json['status']}"
        assert response_json["message"] == "Reset code sent successfully", "Expected reset code sent successfully message."


@pytest.mark.asyncio(loop_scope='session')
async def test_reset_code_unverified_user(session, mocker):
    # Setup: Seed roles, create an unverified user, and other required setup
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)

        # Add an unverified test user
        new_user = {
            "fname": "Test",
            "lname": "User",
            "email": "unverified@example.com",
            "password_hash": "fakehashedpassword",
            "role_id": 1,
            "verified": False
        }
        insert_query = text("""
            INSERT INTO users (fname, lname, email, password_hash, role_id, verified)
            VALUES (:fname, :lname, :email, :password_hash, :role_id, :verified)
        """)
        await session_instance.execute(insert_query, new_user)
        await session_instance.commit()

        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Perform reset code request
        reset_code_data = {
            "email": "unverified@example.com"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("auth/reset-code", json=reset_code_data)

        # Assertions
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        response_json = response.json()
        assert response_json["message"] == "User account not verified.", "Expected 'User account not verified.'"

@pytest.mark.asyncio(loop_scope='session')
async def test_reset_code_user_not_found(session, mocker):
    # Setup: Seed roles, subscription types, and other required setup
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)

        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Test case: Attempt reset code with a non-existent user
        reset_code_data = {
            "email": "nonexistent@example.com"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("auth/reset-code", json=reset_code_data)

        # Assertions
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        response_json = response.json()
        assert response_json["message"] == "User not found.", f"Expected 'User not found.', got {response_json['message']}"

@pytest.mark.asyncio(loop_scope='session')
async def test_reset_code_database_error(session, mocker):
    # Setup: Seed roles and subscription types to maintain consistency
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)

        # Simulate a database error during reset code process
        mocker.patch('app.controllers.auth_controller.db.session', side_effect=Exception("Database error"))

        reset_code_data = {
            "email": "error@example.com"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("auth/reset-code", json=reset_code_data)

        # Assertions
        assert response.status_code == 500, f"Expected 500, got {response.status_code}"
        response_json = response.json()
        assert response_json["message"] == "An unexpected error occurred: An unexpected error occurred. Please try again later.", "Expected unexpected error message."

        