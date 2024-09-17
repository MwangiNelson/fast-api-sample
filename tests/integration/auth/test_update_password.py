import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.controllers.auth.user_auth import pwd_context
from sqlalchemy import text
from tests.integration.test_utils import seed_roles_locally, create_admin_locally, seed_subscription_types
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


@pytest.mark.asyncio(loop_scope='session')
async def test_update_password_successful(session, mocker):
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

        user_query = text("SELECT id FROM users WHERE email = :email")
        result = await session_instance.execute(user_query, {"email": new_user["email"]})
        user_id = result.fetchone()

        # Updated query with named parameters
        insert_subscription_query = text("""
            INSERT INTO subscriptions (user_id, subscription_type_id, start_date, end_date, status)
            VALUES (
                (SELECT id FROM users WHERE email = :email),
                (SELECT id FROM subscription_types WHERE name = 'FREE'),
                NOW(),
                DATE_ADD(NOW(), INTERVAL 365 DAY),
                'ACTIVE'
            )
        """)

        # Provide parameters as a dictionary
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
        logger.debug(f"The response is {response_json}")
        assert response_json["status"] == "success", f"Expected 'success', got {response_json['status']}"
        assert "token" in response_json["data"], "Expected token in response data."

        # Update the user's password
        update_password_data = {
            "user_id": user_id[0],
            "old_password": "password123",
            "new_password": "newpassword123"
        }

        # Perform update password request with the user's token
        headers = {"Authorization": f"Bearer {response_json['data']['token']}"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.put("/auth/update-password", headers=headers, json=update_password_data)

        # Assertions
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        response_json = response.json()

        assert response_json["status"] == "success", f"Expected 'success', got {response_json['status']}"
        assert response_json["message"] == "Password updated successfully", f"Expected 'Password updated successfully', got {response_json['message']}"


@pytest.mark.asyncio(loop_scope='session')
async def test_update_password_unauthenticated(session, mocker):
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)

        hashed_password = pwd_context.hash("password123")
        new_user = {
            "fname": "Test",
            "lname": "User",
            "email": "test@gmail.com",
            "password_hash": hashed_password,
            "role_id": 1,
            "verified": True
        }
        insert_query = text("""
            INSERT INTO users (fname, lname, email, password_hash, role_id, verified)
            VALUES (:fname, :lname, :email, :password_hash, :role_id, :verified)
        """)
        await session_instance.execute(insert_query, new_user)
        await session_instance.commit()

        user_query = text("SELECT id FROM users WHERE email = :email")
        result = await session_instance.execute(user_query, {"email": new_user["email"]})
        user_id = result.fetchone()

        insert_subscription_query = text("""
            INSERT INTO subscriptions (user_id, subscription_type_id, start_date, end_date, status)
            VALUES (
                (SELECT id FROM users WHERE email = :email),
                (SELECT id FROM subscription_types WHERE name = 'FREE'),
                NOW(),
                DATE_ADD(NOW(), INTERVAL 365 DAY),
                'ACTIVE'
            )
        """)
        await session_instance.execute(insert_subscription_query, {"email": new_user["email"]})
        await session_instance.commit()

        logger.debug("Test user and subscription created.")

        update_password_data = {
            "user_id": user_id[0],
            "old_password": "password123",
            "new_password": "newpassword123"
        }

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.put("/auth/update-password", json=update_password_data)

        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        response_json = response.json()
        print(f"The JSON response is: {response_json}")

        status = response_json.get("status", "Key 'status' not found in response")
        message = response_json.get("message", "Key 'message' not found in response")
        #assert json.details == "Not authenticated", f"Expected 'Not authenticated', got {json.details}"
        assert response_json["detail"] == "Not authenticated", f"Expected 'Not authenticated', got {response_json['detail']}"


@pytest.mark.asyncio(loop_scope='session')
async def test_update_password_invalid_old_password(session, mocker):
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)

        hashed_password = pwd_context.hash("password123")
        new_user = {
            "fname": "Test",
            "lname": "User",
            "email": "test@gmail.com",
            "password_hash": hashed_password,
            "role_id": 1,
            "verified": True
        }

        insert_query = text("""
            INSERT INTO users (fname, lname, email, password_hash, role_id, verified)
            VALUES (:fname, :lname, :email, :password_hash, :role_id, :verified)
        """)

        await session_instance.execute(insert_query, new_user)
        await session_instance.commit()

        user_query = text("SELECT id FROM users WHERE email = :email")
        result = await session_instance.execute(user_query, {"email": new_user["email"]})

        user_id = result.fetchone()

        insert_subscription_query = text("""

            INSERT INTO subscriptions (user_id, subscription_type_id, start_date, end_date, status)
            VALUES (
                (SELECT id FROM users WHERE email = :email),
                (SELECT id FROM subscription_types WHERE name = 'FREE'),
                NOW(),
                DATE_ADD(NOW(), INTERVAL 365 DAY),
                'ACTIVE'
            )
        """)
        await session_instance.execute(insert_subscription_query, {"email": new_user["email"]})
        await session_instance.commit()

        logger.debug("Test user and subscription created.")

        login_data = {
            "email": "test@gmail.com",
            "password": "password123"
        }

        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/auth/login", json=login_data)

        assert response.status_code == 200, f"Expected 200, got {response.status_code}"

        response_json = response.json()

        assert response_json["status"] == "success", f"Expected 'success', got {response_json['status']}"

        assert "token" in response_json["data"], "Expected token in response data."

        update_password_data = {
            "user_id": user_id[0],
            "old_password": "wrongpassword",
            "new_password": "newpassword123"
        }

        headers = {"Authorization": f"Bearer {response_json['data']['token']}"}

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.put("/auth/update-password", headers=headers, json=update_password_data)

        assert response.status_code == 401, f"Expected 401, got {response.status_code}"
        response_json = response.json()

        assert response_json["status"] == "error", f"Expected 'error', got {response_json['status']}"
        assert response_json["message"] == "Invalid old password.", f"Expected 'Invalid old password', got {response_json['message']}"