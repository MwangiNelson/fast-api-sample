from unittest.mock import AsyncMock
from app.schemas import TokenDataSchema
import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import HTTPException
import io
from app.main import app
from tests.integration.test_utils import create_admin_locally, insert_mock_admin_user, seed_roles_locally, seed_corporate_and_user
import logging

logger = logging.getLogger(__name__)





@pytest.mark.asyncio(loop_scope='session')
async def test_delete_corporate_success(mock_jwt_bearer, mocker, session):
    """
    Test deleting a corporate with a successful response.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        corporate = await seed_corporate_and_user(session_instance)
        corporate_id = corporate["id"]  # Retrieve the corporate ID
        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.delete(f"/admin/corporates/{corporate_id}")

            # Assertions
            response_json = response.json()
            logger.info("*********************************************************************************************************")
            logger.info(response_json)
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        except HTTPException as e:
            pytest.fail(f"HTTPException occurred: {e.detail}")
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_delete_corporate_not_found(mock_jwt_bearer, mocker, session):
    """
    Test deleting a corporate that does not exist.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        corporate = await seed_corporate_and_user(session_instance)
        corporate_id = '123456'  # Non-existent corporate ID
        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.delete(f"/admin/corporates/{corporate_id}")

            # Assertions
            assert response.status_code == 404, f"Expected 404, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "error"
            assert response_json["message"].startswith("Corporate with id")
        except HTTPException as e:
            pytest.fail(f"HTTPException occurred: {e.detail}")
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_delete_corporate_no_admin_user(mock_jwt_bearer_with_corporate_admin, mocker, session):
    """
    Test deleting a corporate with no admin user in the database.
    this should return a 403 error
    """
    async for session_instance in session:
        # Mock the database session
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        corporate = await seed_corporate_and_user(session_instance)
        corporate_id = corporate["id"]
        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.delete(f"/admin/corporates/{corporate_id}")

            # Assertions
            assert response.status_code == 403, f"Expected 403, got {response.status_code}"
            response_json = response.json()
            assert response_json["detail"] == "Admin privileges required"
        except HTTPException as e:
            pytest.fail(f"HTTPException occurred: {e.detail}")
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_delete_corporate_internal_server_error(mock_jwt_bearer, mocker, session):
    """
    Test deleting a corporate with a server error.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        corporate = await seed_corporate_and_user(session_instance)
        corporate_id = corporate["id"]
        try:
            # Mock the delete_corporate function to raise an exception
            mocker.patch('app.repositories.admin_repository.AdminRepo.delete_user_by_corporate', new=AsyncMock(side_effect=Exception("An error occurred")))


            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.delete(f"/admin/corporates/{corporate_id}")

            # Assertions
            assert response.status_code == 500, f"Expected 500, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "error"
            assert response_json["message"] == "An error occurred while deleting corporate"
        except HTTPException as e:
            pytest.fail(f"HTTPException occurred: {e.detail}")
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_delete_corporate_related_entities_deleted(mock_jwt_bearer, mocker, session):
    """
    Test deleting a corporate with a successful response.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        corporate = await seed_corporate_and_user(session_instance)
        corporate_id = corporate["id"]
        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.delete(f"/admin/corporates/{corporate_id}")

            # Assertions
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            # Check if the corporate and related entities are deleted
            assert await session_instance.execute("SELECT * FROM corporates WHERE id = :id", {"id": corporate_id}).fetchone() is None
            assert await session_instance.execute("SELECT * FROM users WHERE corporate_id = :id", {"id": corporate_id}).fetchone() is None
        except HTTPException as e:
            pytest.fail(f"HTTPException occurred: {e.detail}")
        finally:
            await session_instance.close()