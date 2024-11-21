from typing import Dict

from decouple import config
from fastapi import HTTPException
import httpx
from intasend import APIService

from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

# Initializes IntaSend API SDK using environment variables for security
publishable_key = config("INTASEND_PUBLISHABLE_KEY")
token = config("INTASEND_PRIVATE_KEY")

# Configuration for IntaSend API
INTASEND_BASE_URL = "https://sandbox.intasend.com/api/v1"
INTASEND_SECRET_KEY = config("INTASEND_PRIVATE_KEY")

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

async def mpesa_stk_push(phone_number: str, email: str, amount: float, narrative: str = "Wallet Deposit") -> dict:
    """
    Initiates an M-Pesa STK Push for wallet deposit using the IntaSend SDK.
    
    Args:
        phone_number (str): The user's phone number (e.g., "2547xxxxxxxx").
        email (str): The user's email address.
        amount (float): Amount to be deposited.
        narrative (str): Reason for deposit.

    Returns:
        dict: Response data including the transaction reference.

    Raises:
        HTTPException: If the SDK call fails.
    """
    try:
        logger.info(f"Initiating M-Pesa STK Push: {phone_number}, {email}, Amount: {amount}")
        response = service.collect.mpesa_stk_push(
            phone_number=phone_number,
            email=email,
            amount=amount,
            narrative=narrative
        )
        logger.info(f"M-Pesa STK Push successful: {response}")
        return response
    except Exception as e:
        logger.error(f"Failed to initiate M-Pesa STK Push: {str(e)}")
        raise HTTPException(
            status_code=500,
            detail="Failed to initiate M-Pesa STK Push."
        )
    

async def create_intasend_customer(email: str, first_name: str, last_name: str, reference: str) -> str:
    """
    Creates a customer in IntaSend.

    Args:
        email (str): Customer email.
        first_name (str): Customer first name.
        last_name (str): Customer last name.
        reference (str): Unique reference ID for the customer.

    Returns:
        str: The IntaSend customer ID.

    Raises:
        HTTPException: If the API request fails.
    """
    url = f"{INTASEND_BASE_URL}/subscriptions-customers/"
    payload = {
        "email": email,
        "first_name": first_name,
        "last_name": last_name,
        "reference": reference
    }
    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "Authorization": f"Bearer {INTASEND_SECRET_KEY}"
    }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, json=payload, headers=headers)
            await response.aread()  # Ensures response is fully read
            await response.raise_for_status()
            
            data = response.json()
            customer_id = data.get("customer_id")
            if not customer_id:
                raise ValueError("No customer_id in response")
            return customer_id
        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to create IntaSend customer: {e.response.text}")
            raise HTTPException(status_code=e.response.status_code, detail="Failed to create customer in IntaSend.")
        except (ValueError, AttributeError) as e:
            logger.error(f"Invalid response from IntaSend: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail="Invalid response from IntaSend."
            ) from e
        except Exception as e:
            logger.error(f"Unexpected error while creating IntaSend customer: {str(e)}")
            raise HTTPException(status_code=500, detail="Unexpected error occurred while creating customer in IntaSend.")

async def create_intasend_plan(name: str, currency: str, frequency: int, frequency_unit: str, billing_cycles: int, amount: float) -> str:
    """
    Creates a subscription plan in IntaSend.

    Args:
        name (str): Plan name.
        currency (str): Plan currency (e.g., 'KES').
        frequency (int): Frequency of billing (e.g., 1).
        frequency_unit (str): Unit for frequency (e.g., 'M' for months).
        billing_cycles (int): Number of billing cycles.
        amount (float): Amount to be billed.

    Returns:
        str: The IntaSend plan ID.

    Raises:
        HTTPException: If the API request fails.
    """
    url = f"{INTASEND_BASE_URL}/subscriptions-plans/"
    payload = {
        "currency": currency,
        "name": name,
        "frequency": frequency,
        "frequency_unit": frequency_unit,
        "billing_cycles": billing_cycles,
        "amount": f"{amount:.2f}"
    }
    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "Authorization": f"Bearer {INTASEND_SECRET_KEY}"
    }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, json=payload, headers=headers)
            await response.aread()  # Ensures response is fully read
            await response.raise_for_status()
            
            data = response.json()
            plan_id = data.get("plan_id")
            if not plan_id:
                raise ValueError("No plan_id in response")
            return plan_id
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to create IntaSend plan: {e.response.text}")
            raise HTTPException(
                status_code=e.response.status_code,
                detail="Failed to create subscription plan in IntaSend."
            ) from e
        except (ValueError, AttributeError) as e:
            logger.error(f"Invalid response from IntaSend: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail="Invalid response from IntaSend."
            ) from e
        except Exception as e:
            logger.error(f"Unexpected error while creating IntaSend plan: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail="Unexpected error occurred while creating subscription plan in IntaSend."
            ) from e

async def subscribe_to_intasend_plan(customer_id: str, plan_id: str, reference: str, start_date: str) -> Dict[str, str]:
    """
    Subscribes a customer to an IntaSend plan.

    Args:
        customer_id (str): IntaSend customer ID.
        plan_id (str): IntaSend plan ID.
        reference (str): Unique reference for the subscription.
        start_date (str): Start date for the subscription (ISO format).

    Returns:
        Dict[str, str]: Subscription details including setup URL and subscription ID.

    Raises:
        HTTPException: If the API request fails.
    """
    url = f"{INTASEND_BASE_URL}/subscriptions/"
    payload = {
        "customer_id": customer_id,
        "plan_id": plan_id,
        "reference": reference,
        "start_date": start_date,
        "redirect_url": config("REDIRECT_URL", default="")
    }
    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "Authorization": f"Bearer {INTASEND_SECRET_KEY}"
    }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, json=payload, headers=headers)
            await response.aread()  # Ensure response is fully read
            await response.raise_for_status()
            
            data = response.json()
            subscription_id = data.get("subscription_id")
            setup_url = data.get("setup_url")
            
            if not subscription_id or not setup_url:
                raise ValueError("Missing subscription_id or setup_url in response")
                
            return {
                "subscription_id": subscription_id,
                "setup_url": setup_url
            }
            
        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to subscribe to IntaSend plan: {e.response.text}")
            raise HTTPException(
                status_code=e.response.status_code,
                detail="Failed to subscribe to plan in IntaSend."
            ) from e
        except (ValueError, AttributeError) as e:
            logger.error(f"Invalid response from IntaSend: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail="Invalid response from IntaSend."
            ) from e
        except Exception as e:
            logger.error(f"Unexpected error while subscribing to IntaSend plan: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail="Unexpected error occurred while subscribing to plan in IntaSend."
            ) from e

async def unsubscribe_from_plan(subscription_id: str) -> Dict[str, any]:
    """
    Unsubscribes a customer from an IntaSend subscription plan.

    Args:
        subscription_id (str): The ID of the subscription to cancel.

    Returns:
        Dict[str, any]: Response data including subscription details.

    Raises:
        HTTPException: If the API request fails.
    """
    url = f"{INTASEND_BASE_URL}/subscriptions/{subscription_id}/unsubscribe/"
    headers = {
        "accept": "application/json",
        "content-type": "application/json",
        "Authorization": f"Bearer {INTASEND_SECRET_KEY}"
    }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(url, headers=headers)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as e:
            logger.error(f"Failed to unsubscribe from plan: {e.response.text}")
            raise HTTPException(
                status_code=e.response.status_code, 
                detail="Failed to unsubscribe from plan."
            )
        except Exception as e:
            logger.error(f"Unexpected error while unsubscribing from plan: {str(e)}")
            raise HTTPException(
                status_code=500, 
                detail="Unexpected error occurred while unsubscribing from plan."
            )
