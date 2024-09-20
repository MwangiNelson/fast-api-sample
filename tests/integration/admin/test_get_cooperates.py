from unittest.mock import AsyncMock
from app.schemas import TokenDataSchema
import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import UploadFile
import io
from app.main import app
from tests.integration.test_utils import create_admin_locally, seed_roles_locally


#test 200
@pytest.mark.asyncio(loop_scope='session')
async def test_get_corporates_success(override_admin_role_required, mocker, session):
    """
    Test getting all corporates with a successful response.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        # mocker.patch('app.repositories.admin_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
      
        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get("admin/corporates")

            # Assertions
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "success"
            assert "corporates" in response_json["data"]
        finally:
            await session_instance.close()
