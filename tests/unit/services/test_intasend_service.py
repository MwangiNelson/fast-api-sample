import pytest
from unittest.mock import patch
from app.services.intasend_service import initiate_payment
from fastapi import HTTPException

@pytest.mark.asyncio
async def test_initiate_payment_success():
    # Mock response from IntaSend API
    mock_response = {"url": "https://payment.example.com/checkout"}
    with patch("app.services.intasend_service.service.collect.checkout", return_value=mock_response):
        response = initiate_payment("test@example.com", 1000, "TEST_REF")
        assert response["url"] == mock_response["url"]

@pytest.mark.asyncio
async def test_initiate_payment_failure():
    # Mock exception from IntaSend API
    with patch("app.services.intasend_service.service.collect.checkout", side_effect=HTTPException(status_code=500, detail="Payment initiation failed")):
        with pytest.raises(HTTPException) as excinfo:
            initiate_payment("test@example.com", 1000, "TEST_REF")
        assert excinfo.value.status_code == 500
        assert "Payment initiation failed" in str(excinfo.value)

import pytest
from datetime import datetime, timezone
from unittest.mock import patch, AsyncMock
from fastapi import HTTPException
import httpx
from app.services.intasend_service import (
    create_intasend_customer,
    create_intasend_plan,
    subscribe_to_intasend_plan
)

# Test create_intasend_customer
@pytest.mark.asyncio
async def test_create_intasend_customer_success():
    mock_response = {
        "customer_id": "CUST_123",
        "email": "test@example.com",
        "first_name": "Test",
        "last_name": "User"
    }
    
    with patch("httpx.AsyncClient.post") as mock_post:
        mock_post.return_value = AsyncMock(
            status_code=200,
            json=lambda: mock_response,
            raise_for_status=AsyncMock()
        )
        
        customer_id = await create_intasend_customer(
            email="test@example.com",
            first_name="Test",
            last_name="User",
            reference="CUST_REF_1"
        )
        
        assert customer_id == "CUST_123"
        mock_post.assert_called_once()

@pytest.mark.asyncio
async def test_create_intasend_customer_api_error():
    with patch("httpx.AsyncClient.post") as mock_post:
        # Create mock response
        mock_response = AsyncMock()
        mock_response.status_code = 400
        mock_response.text = "Invalid customer data"
        mock_response.aread = AsyncMock()  # Add mock for aread()
        
        # Create HTTP error
        error = httpx.HTTPStatusError(
            "400 Bad Request",
            request=httpx.Request("POST", "http://test"),
            response=mock_response
        )
        
        # Set up raise_for_status to raise the error
        mock_response.raise_for_status = AsyncMock(side_effect=error)
        mock_post.return_value = mock_response

        # Test the error case
        with pytest.raises(HTTPException) as exc_info:
            await create_intasend_customer(
                email="test@example.com",
                first_name="Test",
                last_name="User",
                reference="CUST_REF_1"
            )
        
        assert exc_info.value.status_code == 400
        assert "Failed to create customer in IntaSend" in str(exc_info.value.detail)

# Test create_intasend_plan
@pytest.mark.asyncio
async def test_create_intasend_plan_success():
    mock_response = {
        "plan_id": "PLAN_123",
        "name": "Premium Plan",
        "amount": "1000.00"
    }
    
    with patch("httpx.AsyncClient.post") as mock_post:
        mock_post.return_value = AsyncMock(
            status_code=200,
            json=lambda: mock_response,
            raise_for_status=AsyncMock()
        )
        
        plan_id = await create_intasend_plan(
            name="Premium Plan",
            currency="KES",
            frequency=1,
            frequency_unit="M",
            billing_cycles=12,
            amount=1000.00
        )
        
        assert plan_id == "PLAN_123"
        mock_post.assert_called_once()

@pytest.mark.asyncio
async def test_create_intasend_plan_api_error():
    with patch("httpx.AsyncClient.post") as mock_post:
        # Create mock response
        mock_response = AsyncMock()
        mock_response.status_code = 400
        mock_response.text = "Invalid plan data"
        mock_response.aread = AsyncMock()  # Add mock for aread()
        
        # Create HTTP error
        error = httpx.HTTPStatusError(
            "400 Bad Request",
            request=httpx.Request("POST", "http://test"),
            response=mock_response
        )
        
        # Set up raise_for_status to raise the error
        mock_response.raise_for_status = AsyncMock(side_effect=error)
        mock_post.return_value = mock_response

        with pytest.raises(HTTPException) as exc_info:
            await create_intasend_plan(
                name="Premium Plan",
                currency="KES",
                frequency=1,
                frequency_unit="M",
                billing_cycles=12,
                amount=1000.00
            )
        
        assert exc_info.value.status_code == 400
        assert "Failed to create subscription plan in IntaSend" 

# Test subscribe_to_intasend_plan
@pytest.mark.asyncio
async def test_subscribe_to_intasend_plan_success():
    mock_response = {
        "subscription_id": "SUB_123",
        "setup_url": "https://sandbox.intasend.com/checkout/setup/123",
        "status": "pending"
    }
    
    with patch("httpx.AsyncClient.post") as mock_post:
        mock_post.return_value = AsyncMock(
            status_code=201,
            json=lambda: mock_response,
            raise_for_status=AsyncMock()
        )
        
        result = await subscribe_to_intasend_plan(
            customer_id="CUST_123",
            plan_id="PLAN_123",
            reference="SUB_REF_1",
            start_date=datetime.now(timezone.utc).isoformat()
        )
        
        assert result["subscription_id"] == "SUB_123"
        assert result["setup_url"] == "https://sandbox.intasend.com/checkout/setup/123"
        mock_post.assert_called_once()

@pytest.mark.asyncio
async def test_subscribe_to_intasend_plan_api_error():
    with patch("httpx.AsyncClient.post") as mock_post:
        mock_post.return_value = AsyncMock(
            status_code=400,
            text="Invalid subscription data",
            raise_for_status=AsyncMock(
                side_effect=httpx.HTTPStatusError(
                    "400 Bad Request",
                    request=AsyncMock(),
                    response=AsyncMock(status_code=400, text="Invalid subscription data")
                )
            )
        )
        
        with pytest.raises(HTTPException) as exc_info:
            await subscribe_to_intasend_plan(
                customer_id="CUST_123",
                plan_id="PLAN_123",
                reference="SUB_REF_1",
                start_date=datetime.now(timezone.utc).isoformat()
            )
        
        assert exc_info.value.status_code == 400
        assert "Failed to subscribe to plan in IntaSend" in str(exc_info.value.detail)

# # Test network errors
# @pytest.mark.asyncio
# async def test_network_error_handling():
#     with patch("httpx.AsyncClient.post") as mock_post:
#         mock_post.side_effect = httpx.NetworkError("Connection failed")
        
#         with pytest.raises(HTTPException) as exc_info:
#             await create_intasend_customer(
#                 email="test@example.com",
#                 first_name="Test",
#                 last_name="User",
#                 reference="CUST_REF_1"
#             )
        
#         assert exc_info.value.status_code == 500
#         assert "Unexpected error" in str(exc_info.value.detail)