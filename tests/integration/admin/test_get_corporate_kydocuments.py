from unittest.mock import AsyncMock
from app.schemas import TokenDataSchema
import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import UploadFile, HTTPException
import io
from app.main import app
from tests.integration.test_utils import create_admin_locally, insert_mock_admin_user, seed_roles_locally, seed_corporate_and_user, seed_corporate_kyc_docs
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporates_kycdoc_success(mock_jwt_bearer,  mocker, session):
    """
    Test getting all corporates with a successful response.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        corporate = await seed_corporate_and_user(session_instance)
        corporate_id = corporate["id"]  # Retrieve the corporate 
        await seed_corporate_kyc_docs(session_instance)

        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get(f"/admin/corporates/{corporate_id}/kyc_documents")


            # Assertions
            response_json = response.json()
            logger.info("****************************************************************")
            logger.info(response_json)
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        except HTTPException as e:
            pytest.fail(f"HTTPException occurred: {e.detail}")
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporates_kycdoc_no_docs(mock_jwt_bearer,  mocker, session):
    """
    Test getting all corporates with no KYC documents.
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
                response = await ac.get(f"/admin/corporates/{corporate_id}/kyc_documents")

            # Assertions
            response_json = response.json()
            assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        except HTTPException as e:
            pytest.fail(f"HTTPException occurred: {e.detail}")
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporates_kycdoc_invalid_corporate_id(mock_jwt_bearer,  mocker, session):
    """
    Test getting all corporates with an invalid corporate ID.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_corporate_and_user(session_instance)
        corporate_id = 9999  # Invalid corporate ID

        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get(f"/admin/corporates/{corporate_id}/kyc_documents")

            # Assertions
            response_json = response.json()
            assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        except HTTPException as e:
            pytest.fail(f"HTTPException occurred: {e.detail}")
        finally:
            await session_instance.close()

#try with none admin user
@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporates_kycdoc_non_admin_user(mock_jwt_bearer_with_corporate_admin, mocker, session):
    """
    Test getting all corporates with a non-admin user.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_corporate_and_user(session_instance)
        corporate_id = 1 
        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get(f"/admin/corporates/{corporate_id}/kyc_documents")

            # Assertions
            response_json = response.json()
            assert response.status_code == 403, f"Expected 403, got {response.status_code}"
        except HTTPException as e:
            pytest.fail(f"HTTPException occurred: {e.detail}")
        finally:
            await session_instance.close()


#500 error  test
@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporates_kycdoc_error(mock_jwt_bearer,  mocker, session):
    """
    Test getting all corporates with a server error.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        corporate = await seed_corporate_and_user(session_instance)
        corporate_id = corporate["id"]
        
        mocker.patch('app.repositories.kyc_repository.KycRepo.get_documents_by_corporate_id', new=AsyncMock(side_effect=Exception("An error occurred")))

        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get(f"/admin/corporates/{corporate_id}/kyc_documents")

            # Assertions
            response_json = response.json()
            assert response.status_code == 500, f"Expected 500, got {response.status_code}"
        except HTTPException as e:
            pytest.fail(f"HTTPException occurred: {e.detail}")
        finally:
            await session_instance.close()