import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from tests.integration.test_utils import insert_mock_corporate_and_user
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)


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

@pytest.mark.asyncio(loop_scope='session')
async def test_update_payment_method_success(override_get_current_user, mocker, session):
    """
    Test successfully updating a payment method for the corporate admin.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        try:
            create_payload = {
                "method_name": "visa",
                "address": "1234 Payment Street",
                "payment_details": "**** **** **** 1234",
                "status": "active"
            }
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                create_response = await ac.post("/corporate-admin/payment-methods", json=create_payload)
            created_data = create_response.json()["data"]
            
            # Now perform the update
            update_payload = {
                "method_name": "mastercard",
                "address": "5678 Payment Ave",
                "payment_details": "**** **** **** 5678",
                "status": "inactive"
            }
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                update_response = await ac.put(f"/corporate-admin/payment-methods/{created_data['id']}", json=update_payload)

            # Assertions for update success
            assert update_response.status_code == 200, f"Expected 200, got {update_response.status_code}"
            update_response_json = update_response.json()
            assert update_response_json["status"] == "success"
            assert update_response_json["message"] == "Payment method updated successfully."
            assert update_response_json["data"]["method_name"] == "mastercard"
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_update_payment_method_validation_error(override_get_current_user, mocker, session):
    """
    Test updating a payment method with missing required fields.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        try:
            create_payload = {
                "method_name": "visa",
                "address": "1234 Payment Street",
                "payment_details": "**** **** **** 1234",
                "status": "active"
            }
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                create_response = await ac.post("/corporate-admin/payment-methods", json=create_payload)
            created_data = create_response.json()["data"]
            
            # Attempt to update with missing required fields
            update_payload = {
                "address": "5678 Payment Ave"  # Missing method_name and payment_details
            }
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                update_response = await ac.put(f"/corporate-admin/payment-methods/{created_data['id']}", json=update_payload)

            # Assertions for validation error
            assert update_response.status_code == 422, f"Expected 422, got {update_response.status_code}"
            update_response_json = update_response.json()
            assert "detail" in update_response_json
            assert update_response_json["detail"][0]["msg"] == "Field required", "Expected 'Field required' error."
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_update_payment_method_not_found(override_get_current_user, mocker, session):
    """
    Test updating a payment method that does not exist.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        try:
            # Attempting to update a non-existing payment method (using an invalid ID)
            update_payload = {
                "method_name": "visa",
                "address": "5678 Payment Ave",
                "payment_details": "**** **** **** 5678",
                "status": "inactive"
            }
            invalid_payment_method_id = 9999  # This ID doesn't exist
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                update_response = await ac.put(f"/corporate-admin/payment-methods/{invalid_payment_method_id}", json=update_payload)

            # Assertions for not found error
            assert update_response.status_code == 404, f"Expected 404, got {update_response.status_code}"
            update_response_json = update_response.json()
            assert update_response_json["status"] == "error"
            assert update_response_json["message"] == "Payment method not found."
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_delete_payment_method_success(override_get_current_user, mocker, session):
    """
    Test successfully deleting a payment method for the corporate admin.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        try:
            # First, create a payment method to delete
            create_payload = {
                "method_name": "visa",
                "address": "1234 Payment Street",
                "payment_details": "**** **** **** 1234",
                "status": "active"
            }
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                create_response = await ac.post("/corporate-admin/payment-methods", json=create_payload)
            created_data = create_response.json()["data"]
            
            # Now delete the payment method
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                delete_response = await ac.delete(f"/corporate-admin/payment-methods/{created_data['id']}")

            # Assertions for delete success
            assert delete_response.status_code == 200, f"Expected 200, got {delete_response.status_code}"
            delete_response_json = delete_response.json()
            assert delete_response_json["status"] == "success"
            assert delete_response_json["message"] == "Payment method deleted successfully."
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_delete_payment_method_not_found(override_get_current_user, mocker, session):
    """
    Test deleting a payment method that does not exist.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        try:
            # Attempts to delete a non-existing payment method (using an invalid ID)
            invalid_payment_method_id = 9999  # This ID doesn't exist
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                delete_response = await ac.delete(f"/corporate-admin/payment-methods/{invalid_payment_method_id}")

            # Assertions for not found error
            assert delete_response.status_code == 404, f"Expected 404, got {delete_response.status_code}"
            delete_response_json = delete_response.json()
            assert delete_response_json["status"] == "error"
            assert delete_response_json["message"] == "Payment method not found."
        finally:
            await session_instance.close()
