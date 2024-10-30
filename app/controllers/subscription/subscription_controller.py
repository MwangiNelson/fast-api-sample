from app.repositories.subscription_type_repo import SubscriptionTypeRepo
from app.services.intasend_service import initiate_payment
from app.helpers.logging_config import get_logger
from fastapi import HTTPException, status

logger = get_logger(__name__)


async def create_subscription_payment(subscription_type_id: int, current_user):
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

        # Determine amount of chosen sub and user type
        amount = subscription.amount
        
        logger.info(f"Processing payment for user: {current_user.email}")
        
        # TODO: Fetch and validate billing information for user, Implement the  logic in the BillingRepo
        
        # TODO: Raise appropriate exception if billing info is missing

        # TODO: Create a pending transaction in the DB (to be implemented in repo)
        

        # Initiate payment with IntaSend
        payment_data = initiate_payment(current_user.email, amount)

        return payment_data
    
    except HTTPException as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    
    except Exception as e:
        logger.error(f"An error occurred while creating subscription payment: {e}")
        raise HTTPException(status_code=500, detail="An error occurred while creating subscription payment.") from e
    