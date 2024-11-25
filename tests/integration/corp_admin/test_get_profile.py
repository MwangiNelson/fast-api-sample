import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from tests.integration.test_utils import insert_mock_corporate_and_user

@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporate_profile(override_get_current_user, mocker, session):
    """
    Test fetching corporate profile for a corporate admin.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        # await seed_roles(session_instance)
        await insert_mock_corporate_and_user(session_instance)

        try:
            # Perform the request to fetch the corporate profile
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get("/corporate-admin/profile")

            # Assertions: Check if the response is successful and matches the expected data
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "success"
            assert response_json["message"] == "Corporate profile fetched successfully."
            assert "data" in response_json
            assert "company_name" in response_json["data"]
            assert "company_address" in response_json["data"]
            assert response_json["data"]["company_name"] == "Corporate Example Ltd"
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporate_profile_user_not_found(override_get_current_user, mocker, session):
    """
    Test fetching corporate profile when the user is not found.
    """
    async for session_instance in session:
        # Mock the database session to return None for the user
        mocker.patch('app.repositories.user_repository.UserRepo.get_by_id', return_value=None)

        try:
            # Perform the request to fetch the corporate profile
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get("/corporate-admin/profile")

            # Assertions: Check if the response is a 404 error
            assert response.status_code == 404, f"Expected 404, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "error"
            assert response_json["message"] == "User not found."
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporate_profile_corporate_not_found(override_get_current_user, mocker, session):
    """
    Test fetching corporate profile when the user entity is not found.
    """
    async for session_instance in session:
        # Mock the database session to return None for the corporate entity
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.repositories.corporate_repository.CorporateRepo.get_by_id', return_value=None)
        
        try:
            # Perform the request to fetch the corporate profile
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get("/corporate-admin/profile")

            # Assertions: Check if the response is a 404 error
            assert response.status_code == 404, f"Expected 404, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "error"
            assert response_json["message"] == "User not found."
        finally:
            await session_instance.close()
