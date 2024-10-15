import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.controllers.auth.user_auth import hash_password
from sqlalchemy import text
from tests.integration.test_utils import seed_roles_locally, insert_mock_corporate_and_user, create_admin_locally, seed_subscription_types, seed_corporate_and_user
from app.utils.auth.hashing import hash_password
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


@pytest.mark.asyncio(loop_scope='session')
async def test_update_user_success(mock_jwt_bearer, mocker, session):
    """
    Integration test for updating a user in the database.
    """
    # Setup: Seed roles and create a verified test user
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)
        user = await seed_corporate_and_user(session_instance)
        USER_ID = insert_mock_corporate_and_user(session_instance)
        user_id = USER_ID
        logger.info("*********************************************************************************************************")
        logger.info(user_id)
        logger.info("*********************************************************************************************************")

        try:
            user_update = {
                "fname": "Updated",
                "lname": "User"
            }

            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.put(f"/admin/users/{user_id}", json=user_update)

            # Assertions
            response_json = response.json()
            logger.info("*********************************************************************************************************")
            logger.info(response_json)

            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            assert response_json["status"] == "success", f"Expected 'success', got {response_json['status']}"
            assert response_json["data"]["fname"] == user_update["fname"], f"Expected {user_update['fname']}, got {response_json['data']['fname']}"
            assert response_json["data"]["lname"] == user_update["lname"], f"Expected {user_update['lname']}, got {response_json['data']['lname']}"

        except Exception as e:
            pytest.fail(f"Exception occurred: {e}")
        finally:
            await session_instance.close()

