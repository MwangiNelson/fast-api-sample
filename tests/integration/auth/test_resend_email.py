from unittest.mock import AsyncMock
from app.main import app
import pytest
from httpx import AsyncClient, ASGITransport
from tests.integration.test_utils import seed_roles_locally, create_admin_locally, seed_subscription_types, seed_user_with_unverified_email
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


@pytest.mark.asyncio(loop_scope='session')
async def test_resend_email_success(mocker, session):
    """
    Test resend email with a valid user.
    """
    async for session_instance in session:
        # Mock the database session
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)
        await seed_user_with_unverified_email(session_instance)
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(
                "/auth/resend-email",
                params={"Email": "joetest@gmail.com"}
            )
            assert response.status_code == 200
            response_data = response.json()  # Call the json() method
            assert response_data["status"] == "success"
            assert response_data["message"] == "Email verification code resent successfully"
            assert response_data["data"] is None


@pytest.mark.asyncio(loop_scope='session')
async def test_resend_email_user_not_found(mocker, session):
    """
    Test resend email with a non-existent user.
    """
    async for session_instance in session:
        # Mock the database session
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(
                "/auth/resend-email",
                params={"Email": "testnone@gmail.com"}
            )
            assert response.status_code == 404
            response_data = response.json()
            assert response_data["status"] == "error"
            assert response_data["message"] == "User not found."


@pytest.mark.asyncio(loop_scope='session')
async def test_resend_email_database_error(mocker, session):
    """
    Test resend email with a database error.
    """
    async for session_instance in session:
        mocker.patch('app.controllers.auth.user_auth.send_confirmation_email', new_callable=AsyncMock)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(
                "/auth/resend-email",
                params={"Email": "johndoe@gmail.com"}
            )
            assert response.status_code == 500
            response_data = response.json()
            assert response_data["status"] == "error"
            assert response_data["message"].startswith("An unexpected error occurred")


@pytest.mark.asyncio(loop_scope='session')
async def test_resend_email_user_already_verified(mocker, session):
    """
    Test resend email with a user that has already been verified.
    """
    async for session_instance in session:
        # Mock the database session
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)
        await seed_user_with_unverified_email(session_instance, verified=True)
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(
                "/auth/resend-email",
                params={"Email": "joetest@gmail.com" }
            )
            assert response.status_code == 400
            response_data = response.json()
            assert response_data["status"] == "error"
            assert response_data["message"] == "User already verified."


@pytest.mark.asyncio(loop_scope='session')
async def test_resend_email_user_bad_request(mocker, session):
    """
    Test resend email with a bad request.
    """
    async for session_instance in session:
        # Mock the database session
        mocker.patch('app.repositories.user_repository.db.session', session_instance)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post(
                "/auth/resend-email")
            json={"Email": "janedooh@gmail.com"}
            assert response.status_code == 422
            response_data = response.json()
            