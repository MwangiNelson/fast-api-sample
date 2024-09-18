import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.controllers.auth.user_auth import hash_password
from sqlalchemy import text
from tests.integration.test_utils import seed_roles_locally, create_admin_locally, seed_subscription_types
from app.utils.auth.hashing import hash_password
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


@pytest.mark.asyncio(loop_scope='session')
async def test_get_all_users(session, mocker):
    """
    Integration test for fetching all users in the database.
    """
    # Setup: Seed roles and create a verified test user
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)

        # Hash the password using the application's hash_password
        hashed_password = hash_password("password123")

        # Add a test user to the database with known credentials
        new_user = {
            "fname": "Test",
            "lname": "User",
            "email": "testuser@example.com",
            "password_hash": hashed_password,  # Uses hashed password from hash_password
            "role_id": 2,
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

        # Perform update password request with the user's token
        headers = {"Authorization": f"Bearer {response_json['data']['token']}"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/admin/users", headers=headers)

        # Assertions
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        response_json = response.json()
        logger.debug(f"The response is {response_json}")
        assert response_json["status"] == "success", f"Expected 'success', got {response_json['status']}"
        assert "data" in response_json, "Expected data in response data."

        # Clean up: Delete the test user and subscription
        delete_subscription_query = text("DELETE FROM subscriptions WHERE user_id = :user_id")
        await session_instance.execute(delete_subscription_query, {"user_id": user_id[0]})
        await session_instance.commit()


        delete_user_query = text("DELETE FROM users WHERE email = :email")
        await session_instance.execute(delete_user_query, {"email": new_user["email"]})

        await session_instance.commit()
        logger.debug("Test user and subscription deleted.")


@pytest.mark.asyncio(loop_scope='session')
async def test_get_all_users_unauthorized(session, mocker):
    """
    Integration test for fetching all users in the database.
    """
    # Setup: Seed roles and create a verified test user
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)

        # Hash the password using the application's hash_password
        hashed_password = hash_password("password123")

        # Add a test user to the database with known credentials
        new_user = {
            "fname": "Test",
            "lname": "User",
            "email": "testuser@example.com",
            "password_hash": hashed_password,  # Uses hashed password from hash_password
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

        # Perform update password request with the user's token
        headers = {"Authorization": f"Bearer {response_json['data']['token']}"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/admin/users", headers=headers)

        # Assertions
        assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        response_json = response.json()
        logger.debug(f"The response is {response_json}")
        assert "detail" in response_json, "Expected 'detail' in response data."
        assert response_json["detail"] == "Admin privileges required", f"Unexpected detail: {response_json['detail']}"

        # Clean up: Delete the test user and subscription
        delete_subscription_query = text("DELETE FROM subscriptions WHERE user_id = :user_id")
        await session_instance.execute(delete_subscription_query, {"user_id": user_id[0]})
        await session_instance.commit()


        delete_user_query = text("DELETE FROM users WHERE email = :email")
        await session_instance.execute(delete_user_query, {"email": new_user["email"]})

        await session_instance.commit()
        logger.debug("Test user and subscription deleted.")



@pytest.mark.asyncio(loop_scope='session')
async def test_get_all_users_no_users(session, mocker):
    """
    Integration test for fetching all users in the database.
    """
    # Setup: Seed roles and create a verified test user
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        # await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)

        # Hash the password using the application's hash_password
        hashed_password = hash_password("password123")

        # Add a test user to the database with known credentials
        new_user = {
            "fname": "Test",
            "lname": "User",
            "email": "testuser@example.com",
            "password_hash": hashed_password,  # Uses hashed password from hash_password
            "role_id": 2,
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


        # delete all subscription types
        # Clean up: Delete the test user and subscription
        delete_subscription_query = text("DELETE FROM subscriptions WHERE user_id = :user_id")
        await session_instance.execute(delete_subscription_query, {"user_id": user_id[0]})
        await session_instance.commit()


        delete_user_query = text("DELETE FROM users WHERE email = :email")
        await session_instance.execute(delete_user_query, {"email": new_user["email"]})

        await session_instance.commit()
        logger.debug("Test user and subscription deleted.")

        # Perform a request to get all users

        # Mock the session instance correctly to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        headers = {"Authorization": f"Bearer {response_json['data']['token']}"}
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/admin/users", headers=headers)

        # Assertions
        #log the response
        logger.debug(f"The response is {response.json()}")
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        response_json = response.json()
