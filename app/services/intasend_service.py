from decouple import config
from fastapi import HTTPException
from intasend import APIService
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

# Initializes IntaSend API service using environment variables for security
publishable_key = config("INTASEND_PUBLISHABLE_KEY")
token = config("INTASEND_PRIVATE_KEY")

service = APIService(token=token, publishable_key=publishable_key, test=True)
def initiate_payment(email, amount, api_ref= None, currency="KES"):
    """
    Initiates a payment and returns the checkout URL and token if available.
    """
    redirect_url = config("REDIRECT_URL", default="")

    try:
        response = service.collect.checkout(
            email=email,
            amount=amount,
            currency=currency,
            api_ref=api_ref,
            redirect_url=redirect_url if redirect_url else None
        )
        checkout_url = response.get("url")

        return {"url": checkout_url}
    
    except HTTPException as e:
        logger.error(f"Failed to initiate payment: {str(e)}")
        raise
    except Exception as e:
        logger.error(f"Failed to initiate payment: {str(e)}")
        raise
