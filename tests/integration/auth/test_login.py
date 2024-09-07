import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.controllers.auth_controller import pwd_context
from sqlalchemy import text
from tests.integration.test_utils import seed_roles_locally, create_admin_locally, seed_subscription_types
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


@pytest.mark.asyncio(loop_scope='session')
async def test_login_successful(session, mocker):
    # Setup: Seed roles and create a verified test user
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)

        # Hash the password using the application's pwd_context
        hashed_password = pwd_context.hash("password123")

        # Add a test user to the database with known credentials
        new_user = {
            "fname": "Test",
            "lname": "User",
            "email": "testuser@example.com",
            "password_hash": hashed_password,  # Uses hashed password from pwd_context
            "role_id": 1,
            "verified": True
        }
        insert_query = text("""
            INSERT INTO users (fname, lname, email, password_hash, role_id, verified)
            VALUES (:fname, :lname, :email, :password_hash, :role_id, :verified)
        """)
        await session_instance.execute(insert_query, new_user)
        await session_instance.commit()

        # Insert a default active subscription for the user
        insert_subscription_query = text("""
            INSERT INTO subscriptions (user_id, subscription_type_id, start_date, end_date, status)
            VALUES (
                (SELECT id FROM users WHERE email = :email),
                (SELECT id FROM subscription_types WHERE name = 'FREE'),  -- Adjust to a valid type
                NOW(),
                DATE_ADD(NOW(), INTERVAL 365 DAY),
                'ACTIVE'
            )
        """)
        await session_instance.execute(insert_subscription_query, {"email": new_user["email"]})
        await session_instance.commit()

        logger.debug("Test user and subscription created.")
        # Perform login request
        login_data = {
            "email": "testuser@example.com",
            "password": "password123"
        }
        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/auth/login", json=login_data)

        # Assertions
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        response_json = response.json()
        assert response_json["status"] == "success", f"Expected 'success', got {response_json['status']}"
        assert "token" in response_json["data"], "Expected token in response data."


@pytest.mark.asyncio(loop_scope='session')
async def test_login_unverified_user(session, mocker):
    # Setup: Seed roles, subscription types, and create an unverified test user
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)

        # Add an unverified test user with known credentials
        hashed_password = pwd_context.hash("password123")
        new_user = {
            "fname": "Test",
            "lname": "User",
            "email": "unverified@example.com",
            "password_hash": hashed_password,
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

        # Perform login request
        login_data = {
            "email": "unverified@example.com",
            "password": "password123"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/auth/login", json=login_data)

        # Assertions
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        response_json = response.json()
        assert response_json["message"] == "User account not verified.", f"Expected 'User account not verified.', got {response_json['message']}"


@pytest.mark.asyncio(loop_scope='session')
async def test_login_invalid_password(session, mocker):
    # Setup: Seed roles, subscription types, and create a verified test user
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)

        # Add a verified test user with a known password
        hashed_password = pwd_context.hash("password123")  # Ensure consistency with how the password is hashed
        new_user = {
            "fname": "Test",
            "lname": "User",
            "email": "wrongpassword@example.com",
            "password_hash": hashed_password,  # Uses the correct hash function
            "role_id": 1,
            "verified": True
        }
        insert_query = text("""
            INSERT INTO users (fname, lname, email, password_hash, role_id, verified)
            VALUES (:fname, :lname, :email, :password_hash, :role_id, :verified)
        """)
        await session_instance.execute(insert_query, new_user)
        await session_instance.commit()

        # Mock the session instance to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Attempt to login with an incorrect password
        login_data = {
            "email": "wrongpassword@example.com",
            "password": "incorrectpassword"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/auth/login", json=login_data)

        # Assertions
        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        response_json = response.json()
        assert response_json["message"] == "Invalid email or password.", f"Expected 'Invalid email or password.', got {response_json['message']}"


@pytest.mark.asyncio(loop_scope='session')
async def test_login_user_not_found(session, mocker):
    # Setup: Seed roles and subscription types
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)

        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        # Test case: Attempt login with a non-existent user
        login_data = {
            "email": "nonexistent@example.com",
            "password": "password123"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/auth/login", json=login_data)

        # Assertions
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        response_json = response.json()
        assert response_json["message"] == "User not found.", f"Expected 'User not found.', got {response_json['message']}"

@pytest.mark.asyncio(loop_scope='session')
async def test_login_database_error(session, mocker):
    # Setup: Seed roles and subscription types to maintain consistency
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)

        # Simulate a database error during login
        mocker.patch('app.repositories.user_repository.db.session', side_effect=Exception("Database error"))

        login_data = {
            "email": "error@example.com",
            "password": "password123"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/auth/login", json=login_data)

        # Assertions
        assert response.status_code == 500, f"Expected 500, got {response.status_code}"
        response_json = response.json()
        assert response_json["message"] == "An unexpected error occurred during login.", f"Expected 'An unexpected error occurred during login.', got {response_json['message']}"
