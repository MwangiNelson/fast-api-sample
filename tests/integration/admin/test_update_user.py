import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.controllers.auth.user_auth import hash_password
from sqlalchemy import text
from tests.integration.test_utils import seed_roles_locally, insert_mock_corporate_and_user, create_admin_locally, seed_subscription_types, seed_corporate_and_user
from app.utils.auth.hashing import hash_password
import logging
from app.models.user import User

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)


@pytest.mark.asyncio(loop_scope='session')
async def test_update_user_success(mock_jwt_bearer, mocker, session):
    """
    Integration test for updating a user in the database.
    """
    # Setup: Seed roles and create a verified test user
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.repositories.admin_repository.db.session', session_instance)

        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)
        user = await seed_corporate_and_user(session_instance)
        user_id = await insert_mock_corporate_and_user(session_instance)
        logger.info("*********************************************************************************************************")
        logger.info(f"The user id is: {user_id}")
        logger.info("*********************************************************************************************************")

        try:
            user_update = {
                "fname": "Updateduser",
                "lname": "User"
            }

            # Perform the patch request
            async with AsyncClient(app=app, transport=ASGITransport(app=app), base_url="http://testserver") as ac:
                response = await ac.patch(f"/admin/user/{user_id}", headers=mock_jwt_bearer, json=user_update)

            # Assertions
            response_json = response.json()
            logger.info("*********************************************************************************************************")
            logger.info(response_json)

            #seletc the user from the database
            user_result = await session_instance.execute(text(f"SELECT * FROM users WHERE id = {user_id}"))
            user = user_result.first()
            logger.info(f"The user is: {user}")

            #assert user is not None
            assert user is not None, f"Expected user with id {user_id} to exist in the database"

            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            assert response_json["status"] == "success", f"Expected 'success', got {response_json['status']}"
        except Exception as e:
            pytest.fail(f"Exception occurred: {e}")
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_update_user_failure(mock_jwt_bearer, mocker, session):
    """
    Integration test for updating a user in the database.
    """
    # Setup: Seed roles and create a verified test user
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.repositories.admin_repository.db.session', session_instance)

        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)
        user = await seed_corporate_and_user(session_instance)
        user_id = await insert_mock_corporate_and_user(session_instance)
        logger.info("*********************************************************************************************************")
        logger.info(f"The user id is: {user_id}")
        logger.info("*********************************************************************************************************")

        try:
            user_update = {
                "fname": "Updateduser",
                "lname": "User"
            }

            # Perform the patch request
            async with AsyncClient(app=app, transport=ASGITransport(app=app), base_url="http://testserver") as ac:
                response = await ac.patch(f"/admin/user/{user_id + 1}", headers=mock_jwt_bearer, json=user_update)

            # Assertions
            response_json = response.json()
            logger.info("*********************************************************************************************************")
            logger.info(response_json)

            #assert user is not None
            assert response.status_code == 404, f"Expected 404, got {response.status_code}"
            assert response_json["status"] == "error", f"Expected 'error', got {response_json['status']}"
        except Exception as e:
            pytest.fail(f"Exception occurred: {e}")
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_update_user_no_user_id_failure(mock_jwt_bearer_with_corporate_admin, mocker, session):
    """
    Integration test for updating a user in the database.
    """
    # Setup: Seed roles and create a verified test user
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.repositories.admin_repository.db.session', session_instance)

        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)
        user = await seed_corporate_and_user(session_instance)
        user_id = await insert_mock_corporate_and_user(session_instance)
        logger.info("*********************************************************************************************************")
        logger.info(f"The user id is: {user_id}")
        logger.info("*********************************************************************************************************")

        try:
            user_update = {
                "fname": "Updateduser",
                "lname": "User"
            }

            # Perform the patch request
            async with AsyncClient(app=app, transport=ASGITransport(app=app), base_url="http://testserver") as ac:
                response = await ac.patch(f"/admin/user/{user_id}", headers= mock_jwt_bearer_with_corporate_admin, json=user_update)

            # Assertions
            response_json = response.json()
            logger.info("*********************************************************************************************************")
            logger.info(response_json)

            #assert user is not None
            assert response.status_code == 403, f"Expected 403, got {response.status_code}"
            assert response_json["detail"] == "Admin privileges required"

        except Exception as e:
            pytest.fail(f"Exception occurred: {e}")
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_update_user_no_admin_user_failure(mock_jwt_bearer, mocker, session):
    """
    Integration test for updating a user in the database.
    test for 500 error
    """
    # Setup: Seed roles and create a verified test user
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.repositories.admin_repository.db.session', session_instance)

        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)
        user = await seed_corporate_and_user(session_instance)
        user_id = await insert_mock_corporate_and_user(session_instance)
        logger.info("*********************************************************************************************************")
        logger.info(f"The user id is: {user_id}")
        logger.info("*********************************************************************************************************")

        try:
            mocker.patch(

                'app.controllers.admin.admin_controller.AdminRepo.update',
                side_effect=Exception("An error occurred while deleting corporate")
                )
            
            user_update = {
                "fname": "Updateduser",
                "lname": "User"
            }

            # Perform the patch request
            async with AsyncClient(app=app, transport=ASGITransport(app=app), base_url="http://testserver") as ac:
                response = await ac.patch(f"/admin/user/{user_id}", headers= mock_jwt_bearer, json=user_update)

            # Assertions
            response_json = response.json()
            logger.info("*********************************************************************************************************")
            logger.info(response_json)

            #assert user is not None
            assert response.status_code == 500, f"Expected 500, got {response.status_code}"
            # assert response_json["detail"] == "An error occurred while updating the user."

        except Exception as e:
            pytest.fail(f"Exception occurred: {e}")
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_update_user_unprocessable_entitiy(mock_jwt_bearer, mocker, session):
    """
    Integration test for updating a user in the database.
    test for 422 error
    """
    # Setup: Seed roles and create a verified test user
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.repositories.admin_repository.db.session', session_instance)

        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_subscription_types(session_instance)
        user = await seed_corporate_and_user(session_instance)
        user_id = await insert_mock_corporate_and_user(session_instance)
        logger.info("*********************************************************************************************************")
        logger.info(f"The user id is: {user_id}")
        logger.info("*********************************************************************************************************")

        try:
            # Perform the patch request
            async with AsyncClient(app=app, transport=ASGITransport(app=app), base_url="http://testserver") as ac:
                response = await ac.patch(f"/admin/user/{user_id}", headers= mock_jwt_bearer, json="hhghjnj")

            # Assertions
            response_json = response.json()
            logger.info("*********************************************************************************************************")
            logger.info(response_json)
            assert response.status_code == 422, f"Expected 422, got {response.status_code}"
            # assert response_json["detail"] == "An error occurred while updating the user."
        except Exception as e:
            pytest.fail(f"Exception occurred: {e}")
        finally:
            await session_instance.close()