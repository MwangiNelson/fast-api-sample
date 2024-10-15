from datetime import datetime, timedelta
from sqlalchemy import select, func
from unittest.mock import AsyncMock
from app.models.api_key import ApiKey
from app.models.billing_detail import BillingDetails, BillingStatus
from app.models.payment_methods import PaymentMethod, PaymentMethodStatus, PaymentMethodType
from app.models.subscription import Subscription, SubscriptionStatus
from app.models.wallet import Wallet
import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import HTTPException
from sqlalchemy.sql import text
import io
from app.main import app
from tests.integration.test_utils import create_admin_locally, insert_mock_admin_user, seed_roles_locally, insert_mock_corporate_and_user, seed_subscription_types
import logging
from app.helpers.logging_config import get_logger
from app.main import app

logger = logging.getLogger(__name__)


@pytest.mark.asyncio(loop_scope='session')
async def test_delete_user(mock_jwt_bearer, mocker, session):
    """
    Test that the delete_user_route deletes a user from the database.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await insert_mock_admin_user(session_instance)
        user_id = await insert_mock_corporate_and_user(session_instance)
        logger.info(f"User ID: {user_id}")

        # send delete request to delete the user
        try:
            async with AsyncClient(app=app, transport=ASGITransport(app=app), base_url="http://testserver") as ac:
                response = await ac.delete(f'/admin/users/{user_id}', headers=mock_jwt_bearer)
                assert response.status_code == 200
                response_json = response.json()
                assert response_json['status'] == 'success'
                assert response_json['message'] == 'User deleted successfully'
        except HTTPException as e:
            logger.error(f"An error occurred while deleting user: {e}")
            raise
        except Exception as e:
            logger.error(f"An unexpected error occurred: {e}")
            raise
        finally:
            # Clean up the database
            await session_instance.execute(text("DELETE FROM users WHERE id=:id"), {"id": user_id})
            await session_instance.commit()
            await session_instance.close()
            logger.info("Database cleaned up successfully.")


@pytest.mark.asyncio(loop_scope='session')
async def test_delete_user_not_found(mock_jwt_bearer, mocker, session):
    """
    Test that the delete_user_route returns a 404 error if the user to be deleted is not found.
    """
    async for session_instance in session:
        # Mock the database session
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        user_id = 54626555555555

        # send delete request to delete the user
        try:
            async with AsyncClient(app=app, transport=ASGITransport(app=app), base_url="http://testserver") as ac:
                response = await ac.delete('/admin/users/{}'.format(user_id), headers=mock_jwt_bearer)
                assert response.status_code == 404
                response_json = response.json()
                assert response_json['detail'] == 'User with id {} not found.'.format(user_id)
        except HTTPException as e:
            logger.error(f"An error occurred while deleting user: {e}")
            raise
        except Exception as e:
            logger.error(f"An unexpected error occurred: {e}")
            raise
        finally:
            await session_instance.close()
            logger.info("Database cleaned up successfully.")


@pytest.mark.asyncio(loop_scope='session')
async def test_delete_user_unauthorized(mock_jwt_bearer_with_corporate_admin, mocker, session):
    """
    Test that the delete_user_route returns a 401 error if the user is not authorized to delete a user.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await insert_mock_admin_user(session_instance)
        user_id = await insert_mock_corporate_and_user(session_instance)
        logger.info(f"User ID: {user_id}")

        # send delete request to delete the user
        try:
            async with AsyncClient(app=app, transport=ASGITransport(app=app), base_url="http://testserver") as ac:
                response = await ac.delete(f'/admin/users/{user_id}')
                assert response.status_code == 403
        except HTTPException as e:
            logger.error(f"An error occurred while deleting user: {e}")
            raise
        except Exception as e:
            logger.error(f"An unexpected error occurred: {e}")
            raise
        finally:
            # Clean up the database
            await session_instance.execute(text("DELETE FROM users WHERE id=:id"), {"id": user_id})
            await session_instance.commit()
            await session_instance.close()
            logger.info("Database cleaned up successfully.")


@pytest.mark.asyncio(loop_scope='session')
async def test_delete_user_internal_server_error(mock_jwt_bearer, mocker, session):
    """
    Test that the delete_user_route returns a 500 error if an unexpected error occurs.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await insert_mock_admin_user(session_instance)
        user_id = await insert_mock_corporate_and_user(session_instance)
        logger.info(f"User ID: {user_id}")

        # Mock the service function to raise an exception
        mocker.patch('app.controllers.admin.admin_controller.AdminRepo.delete_user', new=AsyncMock(side_effect=Exception("An unexpected error occurred.")))

        # send delete request to delete the user
        try:
            async with AsyncClient(app=app, transport=ASGITransport(app=app), base_url="http://testserver") as ac:
                response = await ac.delete(f'/admin/users/{user_id}', headers=mock_jwt_bearer)
                assert response.status_code == 500
        except HTTPException as e:
            logger.error(f"An error occurred while deleting user: {e}")
            raise
        except Exception as e:
            logger.error(f"An unexpected error occurred: {e}")
            raise
        finally:
            # Clean up the database
            await session_instance.execute(text("DELETE FROM users WHERE id=:id"), {"id": user_id})
            await session_instance.commit()
            await session_instance.close()
            logger.info("Database cleaned up successfully.")


@pytest.mark.asyncio(loop_scope='session')
async def test_delete_user_all_childs_deleted(mock_jwt_bearer, mocker, session):
    """
    Test that the delete_user_route deletes a user from the database and all its children.
    """
    async for session_instance in session:
        # Mock the database session and insert a corporate and a corporate admin user
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await insert_mock_admin_user(session_instance)
        await seed_subscription_types(session_instance)

        user_id = await insert_mock_corporate_and_user(session_instance)
        logger.info(f"User ID: {user_id}")

        # seed a user with a subscription

        payment_method = PaymentMethod(
            user_id=user_id,
            address="123 Corporate Blvd",
            method_name=PaymentMethodType.VISA,
            payment_details="4111 1111 1111 1111",
            status=PaymentMethodStatus.ACTIVE
        )
        session_instance.add(payment_method)

        wallet = Wallet(
            user_id=user_id,
            currency="USD",
            balance=1000
        )
        session_instance.add(wallet)

        api_keys = ApiKey(
            user_id=user_id,
            key="123456789",
            expires_at=datetime.now()+timedelta(days=30)
        )
        session_instance.add(api_keys)

        subscription = Subscription(
            user_id=user_id,
            subscription_type_id=1,
            status=SubscriptionStatus.ACTIVE,
            start_date=datetime.now()
        )
        session_instance.add(subscription)



        billing = BillingDetails(
            user_id=user_id,
            billing_name="Corporate Billing",
            billing_address="123 Corporate Billing Lane",
            status=BillingStatus.ACTIVE
        )
        session_instance.add(billing)

        await session_instance.commit()

        # confirm that all the children have been added
        count = await session_instance.scalar(select(func.count()).select_from(PaymentMethod))
        assert count != 0

        # Do the same for other model checks:
        assert await session_instance.scalar(select(func.count()).select_from(Wallet)) != 0
        assert await session_instance.scalar(select(func.count()).select_from(ApiKey)) != 0
        assert await session_instance.scalar(select(func.count()).select_from(Subscription)) != 0
        assert await session_instance.scalar(select(func.count()).select_from(BillingDetails)) != 0

        #print users before deletion
        users = await session_instance.execute(text("SELECT * FROM users WHERE id=:id"), {"id": user_id})
        for user in users:
            logger.info(f"The users before deletion are: {user}")

        # delete user with all its children
        
        async with AsyncClient(app=app, transport=ASGITransport(app=app), base_url="http://testserver") as ac:
            response = await ac.delete(f'/admin/users/{user_id}', headers=mock_jwt_bearer)
            assert response.status_code == 200
            response_json = response.json()
            assert response_json['status'] == 'success'
            assert response_json['message'] == 'User deleted successfully'
    

    
        # confirm that all the children have been deleted
        count = await session_instance.scalar(select(func.count()).select_from(PaymentMethod))
        assert count == 0

        assert await session_instance.scalar(select(func.count()).select_from(PaymentMethod)) == 0
        assert await session_instance.scalar(select(func.count()).select_from(Wallet)) == 0
        assert await session_instance.scalar(select(func.count()).select_from(ApiKey)) == 0
        assert await session_instance.scalar(select(func.count()).select_from(Subscription)) == 0
        assert await session_instance.scalar(select(func.count()).select_from(BillingDetails)) == 0

        #awa

        # Clean up the database
        await session_instance.execute(text("DELETE FROM users WHERE id=:id"), {"id": user_id})
        await session_instance.commit()
        await session_instance.close()
        logger.info("Database cleaned up successfully.")