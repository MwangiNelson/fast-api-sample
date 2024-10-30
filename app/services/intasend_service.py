from decouple import config
from fastapi import HTTPException
from intasend import APIService
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

# Initializes IntaSend API service using environment variables for security
publishable_key = config("INTASEND_PUBLISHABLE_KEY")
token = config("INTASEND_PRIVATE_KEY")

service = APIService(token=token, publishable_key=publishable_key, test=True)
def initiate_payment(email, amount, currency="KES", comment="Subscription Payment"):
    """
    Initiates a payment and returns the checkout URL and token if available.
    """
    try:
        response = service.collect.checkout(
            email=email,
            amount=amount,
            currency=currency,
            comment=comment
        )
        checkout_url = response.get("url")
        payment_token = response.get("payment_token")
        logger.info(f"Payment response: {response}")

        return {"url": checkout_url, "token": payment_token}
    
    except HTTPException as e:
        logger.error(f"Failed to initiate card payment: {str(e)}")
        raise
    except Exception as e:
        logger.error(f"Failed to initiate card payment: {str(e)}")
        raise