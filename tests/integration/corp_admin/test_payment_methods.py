import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from tests.integration.test_utils import insert_mock_corporate_and_user


@pytest.mark.asyncio(loop_scope='session')
async def test_create_payment_method_success(override_get_current_user, mocker, session):
    """
    Test creating a payment method for the corporate admin.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        try:
            # Perform the request to create a payment method
            payload = {
                "method_name": "visa",
                "address": "1234 Payment Street",
                "payment_details": "**** **** **** 1234",
                "status": "active"
            }
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post("/corporate-admin/payment-methods", json=payload)

            # Assertions
            assert response.status_code == 201, f"Expected 201, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "success"
            assert response_json["message"] == "Payment method added successfully."
            assert "data" in response_json
            assert response_json["data"]["method_name"] == "visa"
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_create_payment_method_validation_error(override_get_current_user, mocker, session):
    """
    Test creating a payment method with missing data.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        try:
            # Perform the request with missing required fields (e.g., no method_name)
            payload = {
                "address": "1234 Payment Street",
                "payment_details": "**** **** **** 1234"
            }
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post("/corporate-admin/payment-methods", json=payload)

            # Assertions for validation error
            assert response.status_code == 422, f"Expected 422, got {response.status_code}"
            response_json = response.json()

            # Assert that the 'detail' key exists in the response for validation errors
            assert "detail" in response_json, "Expected validation error details."
            assert response_json["detail"][0]["msg"] == "Field required", f"Expected 'Field required', got {response_json['detail'][0]['msg']}"
            assert response_json["detail"][0]["loc"] == ["body", "method_name"], f"Expected missing 'method_name' in body, got {response_json['detail'][0]['loc']}"
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_get_payment_methods_success(override_get_current_user, mocker, session):
    """
    Test fetching all payment methods for a corporate admin.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        try:
            # Perform the request to fetch payment methods
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get("/corporate-admin/payment-methods")

            # Assertions
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "success"
            assert response_json["message"] == "Payment methods fetched successfully."
            assert "data" in response_json
            assert isinstance(response_json["data"], dict)  # Should return a dict of payment methods
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_get_payment_methods_empty_list(override_get_current_user, mocker, session):
    """
    Test fetching payment methods when there are none available.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        try:
            # Perform the request to fetch payment methods
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get("/corporate-admin/payment-methods")

            # Assertions for empty list
            assert response.status_code == 200, f"Expected 200, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "success"
            assert response_json["message"] == "Payment methods fetched successfully."
            assert response_json["data"] == {"Payment methods": []}, "Expected empty list for payment methods."
        finally:
            await session_instance.close()
