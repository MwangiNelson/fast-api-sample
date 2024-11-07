import uuid
from app.repositories.subscription_type_repo import SubscriptionTypeRepo
from app.schemas import TokenDataSchema
from app.services.intasend_service import initiate_payment
from app.helpers.logging_config import get_logger
from fastapi import HTTPException, status
from app.utils.subscription.subscription_utils import (
    validate_subscription_access
)

logger = get_logger(__name__)


async def create_subscription_payment(subscription_type_id: int, current_user:TokenDataSchema, top_up_amount: float = None):
    """
    Initiates a payment for a subscription and returns the checkout URL and token.
    """
    try:
        # Fetch subscription type the user wants to subscribe to
        subscription = await SubscriptionTypeRepo.get_by_id(subscription_type_id)
        if not subscription:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subscription type not found"
            )
        
        # Validates access based on user type and subscription type
        validate_subscription_access(current_user, subscription)

        if subscription.name == "free":
            # Directly assign the free subscription to the user
            #TODO: Assign the free subscription to the user
            logger.info(f"Free subscription assigned for user ID {current_user}")
            return {"payment_url": "FREE_SUBSCRIPTION"}

        # Ensure non-PAYG subscription
        if subscription.name in {"pay_as_you_go", "corporate_payg"}:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="PAYG subscription not supported here.")

        # Determine amount of chosen sub and user type
        amount = subscription.amount
        
        logger.info(f"Processing payment for user: {current_user.email}")
        
        # TODO: Fetch and validate billing information for the user
        # Check if billing details are available and valid for the current user.
        # If not, raise an appropriate exception, such as missing billing info.

        # Generate a unique reference for tracking the transaction
        api_ref = f"SUB_{uuid.uuid4()}"  # 'SUB_' prefix indicates this is a subscription payment

        # TODO: Create a pending transaction in the database
        # This should include fields like `billing_details_id`, `amount`, `type` (credit or debit),
        #  and `api_ref` for tracking. `status` is already included by default.
        # The pending status will later be updated by the webhook upon completion.        

        # Initiate payment with IntaSend
        payment_url = initiate_payment(current_user.email, amount, api_ref)

        return payment_url
    
    except HTTPException as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    
    except Exception as e:
        logger.error(f"An error occurred while creating subscription payment: {e}")
        raise HTTPException(status_code=500, detail="An error occurred while creating subscription payment.")
    