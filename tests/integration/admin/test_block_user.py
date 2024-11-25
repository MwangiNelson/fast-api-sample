import uuid
import pytest
from httpx import AsyncClient, ASGITransport
from sqlalchemy import text
from app.main import app
from app.utils.seeders.role_seeder import seed_roles
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

@pytest.mark.asyncio(loop_scope='session')
async def test_block_user_success(mock_jwt_bearer, create_user, mocker, session):
    """
    Test successful blocking of a user by an admin.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Create a regular user to be blocked
        new_user = await create_user(
            session_instance,
            role_name="RegularUser",
            email=f"user_to_block_{uuid.uuid4()}@example.com",
            verified=True
        )

        # Fetch user ID from the database
        result = await session_instance.execute(
            text("SELECT id FROM users WHERE email = :email"), {"email": new_user["email"]}
        )
        user_id = result.scalar()
        logger.info(f"User ID: {user_id}")
        
        assert user_id is not None, "User ID should not be None."

        # Perform block operation
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(f"/admin/users/{user_id}/block")

        # Verify the response
        assert response.status_code == 200, f"Expected 200 OK, got {response.status_code}"
        response_json = response.json()
        assert response_json["status"] == "success", "Expected 'success' status"
        assert response_json["message"] == f"User {new_user['email']} has been blocked."

        # Check if the user is now blocked in the database
        result = await session_instance.execute(
            text("SELECT is_blocked FROM users WHERE id = :id"), {"id": user_id}
        )
        is_blocked = bool(result.scalar())
        logger.info(f"Is blocked: {is_blocked}")
        assert is_blocked is True, "User should be blocked but isn't."

@pytest.mark.asyncio(loop_scope='session')
async def test_block_non_existent_user(mock_jwt_bearer, session, mocker):
    """
    Test blocking a non-existent user results in a 404 response.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Attempt to block a non-existent user
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch("/admin/users/999/block")  # Assume ID 999 doesn't exist

        # Verify the response is 404 Not Found
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        assert response.json()["message"] == "User not found."

@pytest.mark.asyncio(loop_scope='session')
async def test_block_already_blocked_user(mock_jwt_bearer, create_user, session, mocker):
    """
    Test blocking an already blocked user behaves idempotently.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Create a user and block them
        new_user = await create_user(
            session_instance,
            role_name="RegularUser",
            email=f"already_blocked_{uuid.uuid4()}@example.com",
            verified=True,
            is_blocked=True  # Already blocked
        )

        # Fetch user ID
        result = await session_instance.execute(
            text("SELECT id FROM users WHERE email = :email"), {"email": new_user["email"]}
        )
        user_id = result.scalar()
        logger.info(f"User ID: {user_id}")
        assert user_id is not None, "User ID should not be None."

        # Try to block the user again
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(f"/admin/users/{user_id}/block")

        # Verify the response is still successful
        assert response.status_code == 200, f"Expected 200 OK, got {response.status_code}"
        assert response.json()["status"] == "success"
        assert response.json()["message"] == f"User {new_user['email']} has been blocked."

@pytest.mark.asyncio(loop_scope='session')
async def test_unauthorized_block_attempt(create_user, session, mocker):
    """
    Test that a non-admin user cannot block another user.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Create a regular user who will attempt to block another user
        regular_user = await create_user(
            session_instance,
            role_name="RegularUser",
            email=f"unauthorized_user_{uuid.uuid4()}@example.com",
            verified=True
        )

        # Fetch the user's ID
        result = await session_instance.execute(
            text("SELECT id FROM users WHERE email = :email"), {"email": regular_user["email"]}
        )
        user_id = result.scalar()
        logger.info(f"Unauthorized User ID: {user_id}")

        # Attempt to block another user as a regular user (should fail)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(f"/admin/users/{user_id}/block")

        # Verify the response is 403 Forbidden
        assert response.status_code == 403, f"Expected 403 Forbidden, got {response.status_code}"

@pytest.mark.asyncio(loop_scope='session')
async def test_block_corporate_admin(mock_jwt_bearer, create_user, create_corporate, session, mocker):
    """
    Test blocking a CorporateAdmin user.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Create a corporate and a corporate admin
        corporate_id = await create_corporate(session_instance)
        corporate_admin = await create_user(
            session_instance,
            role_name="CorporateAdmin",
            email=f"corporate_admin_{uuid.uuid4()}@example.com",
            verified=True,
            corporate=True,
            corporate_id=corporate_id
        )

        # Fetch user ID
        result = await session_instance.execute(
            text("SELECT id FROM users WHERE email = :email"), {"email": corporate_admin["email"]}
        )
        user_id = result.scalar()
        assert user_id is not None, "User ID should not be None."

        # Block the corporate admin
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(f"/admin/users/{user_id}/block")

        # Verify the response is successful
        assert response.status_code == 200, f"Expected 200 OK, got {response.status_code}"
        assert response.json()["status"] == "success"
        assert response.json()["message"] == f"User {corporate_admin['email']} has been blocked."

@pytest.mark.asyncio(loop_scope='session')
async def test_unblock_user_success(mock_jwt_bearer, create_user, session, mocker):
    """
    Test successful unblocking of a user by an admin.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Create a blocked user
        new_user = await create_user(
            session_instance,
            role_name="RegularUser",
            email=f"user_to_unblock_{uuid.uuid4()}@example.com",
            verified=True,
            is_blocked=True
        )

        # Fetch user ID
        result = await session_instance.execute(
            text("SELECT id FROM users WHERE email = :email"), {"email": new_user["email"]}
        )
        user_id = result.scalar()
        assert user_id is not None, "User ID should not be None."

        # Unblock the user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(f"/admin/users/{user_id}/unblock")

        # Verify the response
        assert response.status_code == 200, f"Expected 200 OK, got {response.status_code}"
        response_json = response.json()
        assert response_json["status"] == "success"
        assert response_json["message"] == f"User {new_user['email']} has been unblocked."

        # Check if the user is unblocked in the database
        result = await session_instance.execute(
            text("SELECT is_blocked FROM users WHERE id = :id"), {"id": user_id}
        )
        is_blocked = bool(result.scalar())
        assert is_blocked is False, "User should be unblocked but isn't."

@pytest.mark.asyncio(loop_scope='session')
async def test_unblock_non_existent_user(mock_jwt_bearer, session, mocker):
    """
    Test unblocking a non-existent user results in a 404 response.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Attempt to unblock a non-existent user
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch("/admin/users/999/unblock")  # Assume ID 999 doesn't exist

        # Verify the response is 404 Not Found
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        assert response.json()["message"] == "User not found."

@pytest.mark.asyncio(loop_scope='session')
async def test_unblock_already_unblocked_user(mock_jwt_bearer, create_user, session, mocker):
    """
    Test unblocking an already unblocked user behaves idempotently.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Create an already unblocked user
        new_user = await create_user(
            session_instance,
            role_name="RegularUser",
            email=f"user_already_unblocked_{uuid.uuid4()}@example.com",
            verified=True,
            is_blocked=False  # Already unblocked
        )

        # Fetch user ID
        result = await session_instance.execute(
            text("SELECT id FROM users WHERE email = :email"), {"email": new_user["email"]}
        )
        user_id = result.scalar()
        assert user_id is not None, "User ID should not be None."

        # Try to unblock the user again
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(f"/admin/users/{user_id}/unblock")

        # Verify the response is successful
        assert response.status_code == 200, f"Expected 200 OK, got {response.status_code}"
        assert response.json()["status"] == "success"
        assert response.json()["message"] == f"User {new_user['email']} has been unblocked."

@pytest.mark.asyncio(loop_scope='session')
async def test_unauthorized_unblock_attempt(create_user, session, mocker):
    """
    Test that a non-admin user cannot unblock another user.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Create a regular user
        regular_user = await create_user(
            session_instance,
            role_name="RegularUser",
            email=f"unauthorized_user_{uuid.uuid4()}@example.com",
            verified=True
        )

        # Fetch the user's ID
        result = await session_instance.execute(
            text("SELECT id FROM users WHERE email = :email"), {"email": regular_user["email"]}
        )
        user_id = result.scalar()
        assert user_id is not None, "User ID should not be None."

        # Attempt to unblock another user as a regular user (should fail)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(f"/admin/users/{user_id}/unblock")

        # Verify the response is 403 Forbidden
        assert response.status_code == 403, f"Expected 403 Forbidden, got {response.status_code}"
