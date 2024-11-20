import pytest
from app.models.billing_detail import BillingDetails
from app.repositories.wallet_repository import WalletRepo
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock
from app.main import app
from app.models.transaction import TransactionStatus, TransactionType
from app.models.wallet import Wallet
from app.schemas import TokenDataSchema
from tests.integration.test_utils import create_admin_locally, seed_corporate_and_user, seed_roles_locally, seed_subscription_types
import logging

logger = logging.getLogger(__name__)

@pytest.mark.asyncio(loop_scope='session')
async def test_get_wallet_balance_success(mock_jwt_bearer_with_corporate_admin, mocker, session):
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_corporate_and_user(session_instance)
        await seed_subscription_types(session_instance)
        
                # Create test billing details
        test_billing = BillingDetails(
            user_id= 12345,
            billing_name="Test Billing",
            street="123 Test St",
            city="Test City",
            state="Test State",
            postal_code="12345",
            country="Test Country"
        )
        session_instance.add(test_billing)
        await session_instance.commit()

        # Create test wallet
        test_wallet = Wallet(
            user_id=1,
            corporate_id=None,
            balance=0,
            currency="KES"
        )

        session_instance.add(test_wallet)
        await session_instance.commit()

        # Mock the WalletRepo.get_wallet_balance method
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.repositories.wallet_repository.db.session', session_instance)
        mocker.patch('app.repositories.subscription_repository.db.session', session_instance)
        mocker.patch('app.repositories.billing_repository.db.session', session_instance)

        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get(
                    "/wallet/balance")
                
                # Check the response
                assert response.status_code == 200
                response_json = response.json()
                assert response_json["status"] == "success"
                assert response_json["message"] == "Wallet balance fetched successfully."
                assert "data" in response_json
                assert "balance" in response_json["data"]
                #assert that at the start the balance is zero
                assert response_json["data"]["balance"] == 0

        except Exception as e:
            logger.error(f"An error occurred: {e}")
            assert False
        finally:
            # Clean up
            session_instance.delete(test_wallet)
            session_instance.delete(test_billing)
            await session_instance.commit()
            

@pytest.mark.asyncio(loop_scope='session')
#test for a 500 error

async def test_get_wallet_balance_error(mock_jwt_bearer_with_corporate_admin, mocker, session):
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_corporate_and_user(session_instance)
        await seed_subscription_types(session_instance)
        
                # Create test billing details
        test_billing = BillingDetails(
            user_id= 12345,
            billing_name="Test Billing",
            street="123 Test St",
            city="Test City",
            state="Test State",
            postal_code="12345",
            country="Test Country"
        )
        session_instance.add(test_billing)
        await session_instance.commit()

        # Create test wallet
        test_wallet = Wallet(
            user_id=1,
            corporate_id=None,
            balance=0,
            currency="KES"
        )

        session_instance.add(test_wallet)
        await session_instance.commit()

        # Mock the WalletRepo.get_wallet_balance method
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.repositories.wallet_repository.db.session', session_instance)
        mocker.patch('app.repositories.subscription_repository.db.session', session_instance)
        mocker.patch('app.repositories.billing_repository.db.session', session_instance)

        # Mock the WalletRepo.get_wallet_balance method
        mocker.patch('app.repositories.wallet_repository.WalletRepo.get_or_create_wallet', new_callable=AsyncMock)
        WalletRepo.get_or_create_wallet.side_effect = Exception("An error occurred")

        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get(
                    "/wallet/balance")
                
                # Check the response
                assert response.status_code == 500
                response_json = response.json()
                assert response_json["status"] == "error"
                assert response_json["message"] == "An unexpected error occurred while fetching wallet balance."

        except Exception as e:
            logger.error(f"An error occurred: {e}")
            assert False
        finally:
            # Clean up
            session_instance.delete(test_wallet)
            session_instance.delete(test_billing)
            await session_instance.commit()

#test if the user does not have a wallet its created and the balance is zero not returning a 404 error

@pytest.mark.asyncio(loop_scope='session')
async def test_get_wallet_balance_no_wallet_success(mock_jwt_bearer_with_corporate_admin, mocker, session):
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_corporate_and_user(session_instance)
        await seed_subscription_types(session_instance)
        
                # Create test billing details
        test_billing = BillingDetails(
            user_id= 12345,
            billing_name="Test Billing",
            street="123 Test St",
            city="Test City",
            state="Test State",
            postal_code="12345",
            country="Test Country"
        )
        session_instance.add(test_billing)
        await session_instance.commit()

        # Mock the WalletRepo.get_wallet_balance method
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.repositories.wallet_repository.db.session', session_instance)
        mocker.patch('app.repositories.subscription_repository.db.session', session_instance)
        mocker.patch('app.repositories.billing_repository.db.session', session_instance)

        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get(
                    "/wallet/balance")
                
                # Check the response
                assert response.status_code == 200
                response_json = response.json()
                assert response_json["status"] == "success"
                assert response_json["message"] == "Wallet balance fetched successfully."
                assert "data" in response_json
                assert "balance" in response_json["data"]
                #assert that at the start the balance is zero
                assert response_json["data"]["balance"] == 0

        except Exception as e:
            logger.error(f"An error occurred: {e}")
            assert False
        finally:
            # Clean up
            session_instance.delete(test_billing)
            await session_instance.commit()

#ensure unauthorized users cannot access the route
@pytest.mark.asyncio(loop_scope='session')
async def test_get_wallet_balance_unauthorized(mock_jwt_bearer_with_regular_user, mocker, session):
    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        await seed_corporate_and_user(session_instance)
        await seed_subscription_types(session_instance)
        
                # Create test billing details
        test_billing = BillingDetails(
            user_id= 12345,
            billing_name="Test Billing",
            street="123 Test St",
            city="Test City",
            state="Test State",
            postal_code="12345",
            country="Test Country"
        )
        session_instance.add(test_billing)
        await session_instance.commit()

        # Mock the WalletRepo.get_wallet_balance method
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.repositories.wallet_repository.db.session', session_instance)
        mocker.patch('app.repositories.subscription_repository.db.session', session_instance)
        mocker.patch('app.repositories.billing_repository.db.session', session_instance)

        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get(
                    "/wallet/balance")
                
                # Check the response
                assert response.status_code == 403
                response_json = response.json()
                assert response_json["detail"] == "Not authenticated"

        except Exception as e:
            logger.error(f"An error occurred: {e}")
            assert False
        finally:
            # Clean up
            session_instance.delete(test_billing)
            await session_instance.commit()