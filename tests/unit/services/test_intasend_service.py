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
