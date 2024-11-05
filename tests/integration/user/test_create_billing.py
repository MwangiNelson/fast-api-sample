import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from tests.integration.test_utils import insert_mock_corporate_and_user
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)


@pytest.mark.asyncio(loop_scope='session')
async def test_create_billinginfo(mock_jwt_bearer, override_get_current_user, mocker, session):
    """
    Test creating a billing account.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.billing_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        billing_info = {
    "billing_name": "Test Billing",
    "street": "123 Test Street",
    "city": "Test City",
    "state": "TS",
    "postal_code": "12345",
    "country": "Test Country"
}


        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            headers = {"Authorization": "Bearer test_token"}
            response = await ac.post("/billing/", json=billing_info, headers=headers)
            logger.info("********************************************")
            logger.info(f"The response is: {response}")

        # Assertions
        assert response.status_code == 201
        response_json = response.json()
        assert response_json["status"] == "success"
        assert response_json["message"] == "Billing account created successfully."
        assert "billing_info" in response_json["data"]
        assert response_json["data"]["billing_info"]["billing_name"] == billing_info["billing_name"]
        assert response_json["data"]["billing_info"]["street"] == billing_info["street"]
        assert response_json["data"]["billing_info"]["city"] == billing_info["city"]
        assert response_json["data"]["billing_info"]["state"] == billing_info["state"]
        assert response_json["data"]["billing_info"]["postal_code"] == billing_info["postal_code"]
        assert response_json["data"]["billing_info"]["country"] == billing_info["country"]