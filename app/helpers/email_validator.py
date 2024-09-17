import httpx
from decouple import config
from fastapi import HTTPException
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

# Base URL and API Key for Mailcheck.ai
MAILCHECK_BASE_URL = "https://api.usercheck.com/domain/"
API_KEY = config('MAILCHECK_API_KEY')

async def is_disposable_email(email: str) -> bool:
    """
    Checks if an email domain is disposable using Mailcheck.ai API asynchronously.

    Args:
        email (str): The email address to check.

    Returns:
        bool: True if the email domain is disposable, otherwise False.

    Raises:
        HTTPException: If the API request fails or if the rate limit is exceeded.
    """
    try:
        # Extract domain from the email
        domain = email.split('@')[-1]
        headers = {
            'Authorization': f'Bearer {API_KEY}'
        }
        logger.info(f"Checking disposable email: {domain}")

        # Use httpx for async request
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{MAILCHECK_BASE_URL}{domain}", headers=headers)
        
        logger.info(f"Response: {response.json()}")

        # Handle API responses
        if response.status_code == 429:
            raise HTTPException(status_code=429, detail="Rate limit exceeded for email validation.")
        elif response.status_code == 400:
            raise HTTPException(status_code=400, detail="Invalid email domain format.")
        elif response.status_code != 200:
            raise HTTPException(status_code=500, detail="Error validating email domain.")

        # Check if the domain is disposable
        data = response.json()
        return data.get("disposable", False)
    except httpx.RequestError as e:
        logger.error(f"Error checking disposable email: {e}")
        raise HTTPException(status_code=500, detail="An error occurred while validating the email domain.")
    except Exception as e:
        logger.error(f"Error checking disposable email: {e}")
        raise HTTPException(status_code=500, detail="An error occurred while validating the email domain.")
