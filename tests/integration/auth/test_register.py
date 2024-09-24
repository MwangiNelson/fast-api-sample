import pytest
from unittest.mock import MagicMock
from sqlalchemy import text

from httpx import AsyncClient, ASGITransport

from app.main import app
from tests.integration.test_utils import seed_roles_locally, create_admin_locally

@pytest.mark.asyncio(loop_scope='session')
async def test_register_route(new_user_data, session, mocker):
    # Access the session instance correctly from the async generator
    async for session_instance in session:
        # Clean up: Delete the user before creating to ensure no conflict in the database
        delete_query = text("DELETE FROM users WHERE email = :email")
        await session_instance.execute(delete_query, {"email": new_user_data['email']})
        await session_instance.commit()

        # Seed required roles and create an admin in the database for this test
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)

        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        # mocker.patch('app.helpers.send_email.send_confirmation_email', return_value=True)
        mocker.patch('app.controllers.auth.user_auth.send_confirmation_email', return_value=True)

        # Use AsyncClient to simulate HTTP requests to the app for async testing
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            # Make a POST request to the register endpoint with new user data
            response = await ac.post("/auth/register", json=new_user_data)

            # If registration fails, print the response JSON for debugging
            if response.status_code != 201:
                print("Error response:", response.json())

            # Assertions to validate that the registration was successful
            assert response.status_code == 201, f"Expected status 201, got {response.status_code}"
            response_json = response.json()

            # Ensure the response contains the expected data structure
            assert "data" in response_json, f"Expected 'data' key in the response, got {response_json}"
            assert response_json["data"] is not None, "Expected 'data' to be non-null."
            assert "email" in response_json["data"], f"Expected 'email' key in 'data', got {response_json['data']}"

            # Check that the registered user's email matches the provided email
            assert response_json["data"]["email"] == new_user_data["email"]
            assert response_json["data"]["email_sent"] is True

        # Clean up: Delete the test user from the database after the test
        await session_instance.execute(delete_query, {"email": new_user_data['email']})
        await session_instance.commit()


@pytest.mark.asyncio(loop_scope='session')
async def test_register_sent_email_failure(new_user_data, session, mocker):
        # Access the session instance correctly from the async generator
    async for session_instance in session:
        # Clean up: Delete the user before creating to ensure no conflict in the database
        delete_query = text("DELETE FROM users WHERE email = :email")
        await session_instance.execute(delete_query, {"email": new_user_data['email']})
        await session_instance.commit()

        # Seed required roles and create an admin in the database for this test
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)

        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        # mocker.patch('app.helpers.send_email.send_confirmation_email', return_value=True)
        mocker.patch('app.controllers.auth.user_auth.send_confirmation_email', side_effect=Exception("Test exception"))
        # Use AsyncClient to simulate HTTP requests to the app for async testing
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            # Make a POST request to the register endpoint with new user data
            response = await ac.post("/auth/register", json=new_user_data)

            # If registration fails, print the response JSON for debugging
            if response.status_code != 201:
                print("Error response:", response.json())

            # Assertions to validate that the registration was successful
            assert response.status_code == 201, f"Expected status 201, got {response.status_code}"
            response_json = response.json()

            # Ensure the response contains the expected data structure
            assert "data" in response_json, f"Expected 'data' key in the response, got {response_json}"
            assert response_json["data"] is not None, "Expected 'data' to be non-null."
            assert "email" in response_json["data"], f"Expected 'email' key in 'data', got {response_json['data']}"

            # Check that the registered user's email matches the provided email
            assert response_json["data"]["email"] == new_user_data["email"]
            assert response_json["data"]["email_sent"] is False

        # Clean up: Delete the test user from the database after the test
        await session_instance.execute(delete_query, {"email": new_user_data['email']})
        await session_instance.commit()

@pytest.mark.asyncio(loop_scope='session')
async def test_register_invalid_email_format(session, mocker):
    # Test case: Register with an invalid email format
    invalid_email_data = {
        "fname": "John",
        "lname": "Doe",
        "email": "invalid-email-format",  # Invalid email format
        "password": "securepassword123"
    }
    async for session_instance in session:
        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            # Make a POST request with invalid email data
            response = await ac.post("/auth/register", json=invalid_email_data)

            # Check that the response correctly returns a 400 error for invalid email
            assert response.status_code == 400
            assert response.json()["message"] == "Invalid email format"

@pytest.mark.asyncio(loop_scope='session')
async def test_register_disposable_email(session, mocker):
    # Test case: Register with a disposable email address
    disposable_email_data = {
        "fname": "Jane",
        "lname": "Doe",
        "email": "example@temp-mail.org",  # Disposable email address
        "password": "securepassword123"
    }
    async for session_instance in session:
        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            # Make a POST request with a disposable email address
            response = await ac.post("/auth/register", json=disposable_email_data)

            # Check that the response correctly returns a 400 error for disposable emails
            assert response.status_code == 400
            assert response.json()["message"] == "Disposable emails are not allowed"

@pytest.mark.asyncio(loop_scope='session')
async def test_register_missing_fields(session, mocker):
    # Test case: Register with missing required fields (last name and password)
    missing_fields_data = {
        "fname": "John",
        # Missing lname and password fields
        "email": "john.doe@example.com"
    }
    async for session_instance in session:
        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            # Make a POST request with missing fields
            response = await ac.post("/auth/register", json=missing_fields_data)

            # Check that the response correctly returns a 422 error for missing fields
            assert response.status_code == 422
            assert response.json()["detail"][0]["msg"] == "Field required"
            assert "lname" in [item["loc"][-1] for item in response.json()["detail"]]
            assert "password" in [item["loc"][-1] for item in response.json()["detail"]]

@pytest.mark.asyncio(loop_scope='session')
async def test_register_database_error(new_user_data, session, mocker):
    # Test case: Simulate a database error during registration
    async for session_instance in session:
        # Create a mock session object with a side effect to raise an exception
        mock_session = MagicMock()
        mock_session.execute.side_effect = Exception("Database error")

        # Patch the session used in the repository with the mocked session that raises an error
        mocker.patch('app.repositories.user_repository.db.session', mock_session)

        # Use AsyncClient to simulate a request to the registration endpoint
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            # Attempt to register a user when the database is throwing errors
            response = await ac.post("/auth/register", json=new_user_data)

            # Check that the response correctly returns a 500 error for database issues
            assert response.status_code == 500
            assert response.json()["message"] == "An unexpected error occurred during registration."

@pytest.mark.asyncio(loop_scope='session')
async def test_register_unexpected_field(session, mocker):
    # Test case: Register with unexpected fields in the payload
    unexpected_field_data = {
        "fname": "John",
        "lname": "Doe",
        "email": "john.doe@example.com",
        "password": "securepassword123",
        "age": 30  # Unexpected field not allowed by schema
    }
    async for session_instance in session:
        # Patch the session instance
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            # Make a POST request with unexpected fields
            response = await ac.post("/auth/register", json=unexpected_field_data)

            # Check that the response correctly returns a 422 error for unexpected fields
            assert response.status_code == 422
            assert "extra_forbidden" in response.json()["detail"][0]["type"]
            assert "age" in response.json()["detail"][0]["loc"]

