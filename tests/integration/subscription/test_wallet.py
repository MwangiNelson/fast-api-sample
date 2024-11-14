import pytest
from app.models.billing_detail import BillingDetails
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
async def test_create_wallet_deposit_success(mock_jwt_bearer_with_corporate_admin, mocker, session):
    """
    Test creating a wallet deposit with a successful response.
    """
    async for session_instance in session:
        # Mock the database session and setup test data
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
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

        # Create a test wallet
        # test_wallet = Wallet(id=1, user_id=1, balance=0)
        # session_instance.add(test_wallet)
        # await session_instance.commit()

        # Mock the necessary repository methods
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.repositories.wallet_repository.db.session', session_instance)
        mocker.patch('app.repositories.subscription_repository.db.session', session_instance)
        mocker.patch('app.repositories.billing_repository.db.session', session_instance)


        # Prepare the user token
        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post("/wallet/deposit?amount=100")



        

            # Assertions
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            response_json = response.json()
            assert "payment_url" in response_json["data"]

        except Exception as e:
            pytest.fail(f"Test failed: {str(e)}")
        finally:
            await session_instance.close()


# @pytest.mark.asyncio(loop_scope='session')
# async def test_create_wallet_deposit_invalid_amount(mock_jwt_bearer_with_corporate_admin, mocker, session):
#     """
#     Test creating a wallet deposit with an invalid amount.
#     """
#     async for session_instance in session:
#         # Mock the database session and setup test data
#         mocker.patch('app.repositories.user_repository.db.session', session_instance)
#         await seed_roles_locally(session_instance)
#         await create_admin_locally(session_instance)
#         await seed_corporate_and_user(session_instance)

#         # Prepare the user token
#         user_token = TokenDataSchema(user_id=1, corporate_id=None, email="test@example.com")

#         try:
#             # Perform the request with an invalid amount
#             async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
#                 response = await ac.post("/wallet/deposit?amount=0", json=user_token.dict())

#             # Assertions
#             assert response.status_code == 400, f"Expected 400, got {response.status_code}"
#             response_json = response.json()
#             assert response_json["status"] == "error"
#             assert response_json["message"] == "Invalid deposit amount. Amount must be positive."

#         except Exception as e:
#             pytest.fail(f"Test failed: {str(e)}")
#         finally:
#             await session_instance.close()


# @pytest.mark.asyncio(loop_scope='session')
# async def test_create_wallet_deposit_missing_billing_details(mock_jwt_bearer_with_corporate_admin, mocker, session):
#     """
#     Test creating a wallet deposit when billing details are missing.
#     """
#     async for session_instance in session:
#         # Mock the database session and setup test data
#         mocker.patch('app.repositories.user_repository.db.session', session_instance)
#         await seed_roles_locally(session_instance)
#         await create_admin_locally(session_instance)
#         await seed_corporate_and_user(session_instance)

#         # Create a test wallet
#         test_wallet = Wallet(id=1, user_id=1, balance=0)
#         session_instance.add(test_wallet)
#         await session_instance.commit()

#         # Mock the necessary repository methods
#         mocker.patch('app.repositories.wallet_repository.WalletRepo.get_or_create_wallet', return_value=test_wallet)
#         mocker.patch('app.repositories.billing_repository.BillingRepo.get_by_user_id', return_value=None)  # Simulate missing billing details
#         mocker.patch('app.repositories.subscription_repository.SubscriptionRepo.get_by_user_id', return_value=[])
#         mocker.patch('app.repositories.subscription_repository.SubscriptionRepo.get_subscription_type_by_name', return_value={"id": 1, "duration_in_days": 30})

#         # Prepare the user token
#         user_token = TokenDataSchema(user_id=1, corporate_id=None, email="test@example.com")

#         try:
#             # Perform the request
#             async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
#                 response = await ac.post("/wallet/deposit?amount=100", json=user_token.dict())

#             # Assertions
#             assert response.status_code == 404, f"Expected 404, got {response.status_code}"
#             response_json = response.json()
#             assert response_json["status"] == "error"
#             assert response_json["message"] == "Billing details are required to subscribe."

#         except Exception as e:
#             pytest.fail(f"Test failed: {str(e)}")
#         finally:
#             await session_instance.close()