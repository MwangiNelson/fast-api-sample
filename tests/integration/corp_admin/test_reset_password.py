import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.models.corporate import Corporate
from app.models.user import User
from app.models.role import Role
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

@pytest.mark.asyncio(loop_scope='session')
async def test_reset_password_success(mocker, session: AsyncSession):
    """
    Test successful password reset for a corporate user.
    """
    async for session_instance in session:
        # Seed the Corporate entity
        corporate_entity = Corporate(
            id=1,
            corporate_name="Corporate Example Ltd",
            corporate_address="123 Corporate Lane",
            industry="Technology",
            verification_status="PENDING",
        )
        session_instance.add(corporate_entity)

        # Seed the CorporateUser role
        corporate_user_role = Role(role_name="CorporateUser", permissions={})
        session_instance.add(corporate_user_role)

        await session_instance.commit()

        # Fetch the corporate role and corporate ID to assign to the user
        corporate_id = corporate_entity.id
        role_id = corporate_user_role.id

        # Insert mock user with valid corporate_id and role_id
        mock_user = User(
            id=12345,
            fname="Corporate",
            lname="User",
            email="corporate@example.com",
            password_hash="oldpasswordhash",
            reset_code="VALID_RESET_CODE",
            reset_code_expires=datetime.utcnow() + timedelta(hours=1),
            role_id=role_id,  # Use the seeded role
            corporate_id=corporate_id,  # Use the seeded corporate entity
            verified=True
        )
        session_instance.add(mock_user)
        await session_instance.commit()

        mocker.patch('app.controllers.corporate.corporate_user_controller.db.session', session_instance)

        # Mocking UserRepo.get_by_reset_code to return the inserted user
        mocker.patch('app.repositories.user_repository.UserRepo.get_by_reset_code', return_value=mock_user)

        # Perform the reset password request
        payload = {
            "reset_code": "VALID_RESET_CODE",
            "new_password": "newsecurepassword"
        }

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.put("auth/reset-corporate-password", json=payload)

        # Assertions
        assert response.status_code == 200
        response_json = response.json()
        logger.debug(response_json)
        assert response_json["status"] == "success"
        assert response_json["message"] == "Password updated successfully"

@pytest.mark.asyncio(loop_scope='session')
async def test_reset_password_invalid_code(mocker, session: AsyncSession):
    """
    Test password reset with an invalid reset code.
    """
    async for session_instance in session:
        # Mock UserRepo.get_by_reset_code to return None (invalid code)
        mocker.patch('app.repositories.user_repository.UserRepo.get_by_reset_code', return_value=None)
        mocker.patch('app.controllers.corporate.corporate_user_controller.db.session', session_instance)

        # Perform the reset password request with invalid code
        payload = {
            "reset_code": "INVALID_CODE",
            "new_password": "newsecurepassword"
        }

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.put("auth/reset-corporate-password", json=payload)

        # Assertions for invalid code
        assert response.status_code == 404
        response_json = response.json()
        assert response_json["status"] == "error"
        assert response_json["message"] == "Invalid or expired reset code"


@pytest.mark.asyncio(loop_scope='session')
async def test_reset_password_expired_code(mocker, session: AsyncSession):
    """
    Test password reset with an expired reset code.
    """
    async for session_instance in session:
        # Seed the Corporate entity
        corporate_entity = Corporate(
            id=1,
            corporate_name="Corporate Example Ltd",
            corporate_address="123 Corporate Lane",
            industry="Technology",
            verification_status="PENDING",
        )
        session_instance.add(corporate_entity)


        # Seed the CorporateUser role
        corporate_user_role = Role(role_name="CorporateUser", permissions={})
        session_instance.add(corporate_user_role)

        await session_instance.commit()

        # Fetch the corporate role and corporate ID to assign to the user
        corporate_id = corporate_entity.id
        role_id = corporate_user_role.id

        # Insert mock user with an expired reset code
        mock_user = User(
            id=12345,
            fname="Corporate",
            lname="User",
            email="corporate@example.com",
            password_hash="oldpasswordhash",
            reset_code="EXPIRED_RESET_CODE",
            reset_code_expires=datetime.utcnow() - timedelta(hours=1),  # Expired code
            role_id=role_id,  # Use the seeded role
            corporate_id=corporate_id,  # Use the seeded corporate entity
            verified=True
        )
        session_instance.add(mock_user)
        await session_instance.commit()

        # Perform the reset password request with expired code
        payload = {
            "reset_code": "EXPIRED_RESET_CODE",
            "new_password": "newsecurepassword"
        }
        mocker.patch('app.controllers.corporate.corporate_user_controller.db.session', session_instance)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.put("auth/reset-corporate-password", json=payload)

        # Assertions for expired code
        assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        response_json = response.json()
        assert response_json["status"] == "error"
        assert response_json["message"] == "Invalid or expired reset code"


@pytest.mark.asyncio(loop_scope='session')
async def test_reset_password_missing_fields():
    """
    Test password reset with missing fields (e.g., no password).
    """
    # Perform the reset password request without providing new_password
    payload = {
        "reset_code": "VALID_RESET_CODE",
    }

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.put("auth/reset-corporate-password", json=payload)

    # Assertions for validation error
    assert response.status_code == 422
    response_json = response.json()
    assert "detail" in response_json
    assert response_json["detail"][0]["msg"] == "Field required"


@pytest.mark.asyncio(loop_scope='session')
async def test_reset_password_already_used_code(mocker, session: AsyncSession):
    """
    Test password reset with a reset code that has already been used (reset_code is None).
    """
    async for session_instance in session:
        corporate_entity = Corporate(
            id=1,
            corporate_name="Corporate Example Ltd",
            corporate_address="123 Corporate Lane",
            industry="Technology",
            verification_status="PENDING",
        )
        session_instance.add(corporate_entity)
        corporate_user_role = Role(role_name="CorporateUser", permissions={})
        session_instance.add(corporate_user_role)

        await session_instance.commit()

        # Fetch the corporate role and corporate ID to assign to the user
        corporate_id = corporate_entity.id
        role_id = corporate_user_role.id
        # Insert mock user with a reset code that has been nullified
        mock_user = User(
            id=12345,
            fname="Corporate",
            lname="User",
            email="corporate@example.com",
            password_hash="oldpasswordhash",
            reset_code=None,  # Simulate that the reset code has already been used
            reset_code_expires=None,
            role_id=role_id,
            corporate_id=corporate_id,
            verified=True
        )
        session_instance.add(mock_user)
        await session_instance.commit()

        mocker.patch('app.controllers.corporate.corporate_user_controller.db.session', session_instance)
        # Perform the reset password request
        payload = {
            "reset_code": "SOME_USED_CODE",
            "new_password": "newsecurepassword"
        }

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.put("auth/reset-corporate-password", json=payload)

        # Assertions for used reset code
        assert response.status_code == 404
        response_json = response.json()
        assert response_json["status"] == "error"
        assert response_json["message"] == "Invalid or expired reset code"
