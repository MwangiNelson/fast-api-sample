import pytest
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock
from app.main import app
from app.models.billing_detail import BillingDetails
from tests.integration.test_utils import create_admin_locally, seed_roles_locally
import logging
from app.helpers.logging_config import get_logger

logger = logging.getLogger(__name__)

@pytest.mark.asyncio(loop_scope='session')
async def test_get_billing_success(mock_jwt_bearer, mocker, session):
    """
    Test retrieving billing details with a successful response.
    """
    async for session_instance in session:
        # Mock the database session and setup test data
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        
        # Create test billing details
        test_billing = BillingDetails(
            user_id=1,
            billing_name="Test Billing",
            street="123 Test St",
            city="Test City",
            state="Test State",
            postal_code="12345",
            country="Test Country"
        )
        session_instance.add(test_billing)
        await session_instance.commit()

        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get("/billing/1")

                logger.info(f"*********************************")
                logger.info(f"Response: {response.json()}")

            # Assertions
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "success"
            assert response_json["message"] == "Billing account retrieved successfully."
            
            # Verify billing data
            billing_data = response_json["data"]["data"][0]
            assert billing_data["billing_name"] == "Test Billing"
            assert billing_data["street"] == "123 Test St"
            assert billing_data["city"] == "Test City"

        except Exception as e:
            pytest.fail(f"Test failed: {str(e)}")
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_get_billing_not_found(mock_jwt_bearer, mocker, session):
    """
    Test retrieving billing details when no billing details are found.
    """
    async for session_instance in session:
        # Mock the database session and setup test data
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        
        # Create test billing details
        test_billing = BillingDetails(
            user_id=1,
            billing_name="Test Billing",
            street="123 Test St",
            city="Test City",
            state="Test State",
            postal_code="12345",
            country="Test Country"
        )
        session_instance.add(test_billing)
        await session_instance.commit()

        try:
            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get("/billing/1")

                logger.info(f"*********************************")
                logger.info(f"Response: {response.json()}")

            # Assertions
            assert response.status_code == 404, f"Expected 404, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "success"
            assert response_json["message"] == "Billing account retrieved successfully."
            
            # Verify billing data
            billing_data = response_json["data"]["data"][0]
            assert billing_data["billing_name"] == "Test Billing"
            assert billing_data["street"] == "123 Test St"
            assert billing_data["city"] == "Test City"

        except Exception as e:
            pytest.fail(f"Test failed: {str(e)}")
        finally:
            await session_instance.close()
