import requests
from decouple import config
from fastapi import HTTPException

# Base URL and API Key for Mailcheck.ai
MAILCHECK_BASE_URL = "https://api.usercheck.com/domain/"
API_KEY = config('MAILCHECK_API_KEY')

def is_disposable_email(email: str) -> bool:
    """
    Checks if an email domain is disposable using Mailcheck.ai API.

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

        response = requests.get(f"{MAILCHECK_BASE_URL}{domain}", headers=headers)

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
    except requests.RequestException as e:
        print(f"Error checking disposable email: {e}")
        raise HTTPException(status_code=500, detail="An error occurred while validating the email domain.")
