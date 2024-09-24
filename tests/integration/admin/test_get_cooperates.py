from unittest.mock import AsyncMock
from app.schemas import TokenDataSchema
import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import UploadFile
import io
from app.main import app
from tests.integration.test_utils import create_admin_locally, insert_mock_admin_user, seed_roles_locally, seed_corporate_and_user

@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporates_success(override_admin_role_required, mock_jwt_bearer,  mocker, session):
    """
    Test getting all corporates with a successful response.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_corporate_and_user(session_instance)

        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get("/admin/corporates")

            # Assertions
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "success"
            assert "corporates" in response_json["data"]
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporates_no_corporates(override_admin_role_required, mock_jwt_bearer,  mocker, session):
    """
    Test getting all corporates with no corporates in the database.
    """
    async for session_instance in session:
        # Mock the database session
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)

        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get("/admin/corporates")

            # Assertions
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "success"
            #assert dat is null
            assert response_json["data"] is None
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporates_no_admin_user(override_admin_role_required, mock_jwt_bearer_with_corporate_admin,  mocker, session):
    """
    Test getting all corporates with no admin user in the database.
    this should return a 403 error
    """
    async for session_instance in session:
        # Mock the database session
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)

        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get("/admin/corporates")

            # Assertions
            assert response.status_code == 403, f"Expected 403, got {response.status_code}"
            response_json = response.json()
            assert response_json["detail"] == "Admin privileges required"
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporates_admin_role_required(mocker, session):
    """
    Test getting all corporates with an admin user that does not have the admin role.
    """
    async for session_instance in session:
        # Mock the database session
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        # await create_admin_locally(session_instance, role_name="corporate_admin")

        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get("/admin/corporates")

            # Assertions
            assert response.status_code == 403, f"Expected 403, got {response.status_code}"
            response_json = response.json()
            assert response_json["detail"] == "Not authenticated"
        finally:
            await session_instance.close()


#test 500 error
@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporates_error(override_admin_role_required, mock_jwt_bearer,  mocker, session):
    """
    Test getting all corporates with a server error.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user

        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_corporate_and_user(session_instance)

        # Mock the repository function to raise an exception
        mocker.patch('app.repositories.admin_repository.AdminRepo.get_corporates', new=AsyncMock(side_effect=Exception("An error occurred")))

        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get("/admin/corporates")

            # Assertions
            assert response.status_code == 500, f"Expected 500, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "error"
        finally:
            await session_instance.close()

