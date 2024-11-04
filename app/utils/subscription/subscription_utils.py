from fastapi import HTTPException, status
from app.repositories.subscription_type_repo import SubscriptionTypeRepo
from app.schemas import TokenDataSchema
from app.services.intasend_service import initiate_payment
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

def is_corporate_user(user:TokenDataSchema) -> bool:
    """Check if the user is associated with a corporate account."""
    return user.corporate_id is not None

def is_corporate_admin(user:TokenDataSchema) -> bool:
    """Check if the user has corporate admin privileges."""
    return user.role_name== "CorporateAdmin"

def validate_subscription_access(user:TokenDataSchema, subscription):
    """
    Ensures only eligible users can subscribe to the selected plan.
    Raises HTTPException if access is not allowed.
    """
    if is_corporate_user(user):
        if not is_corporate_admin(user):
            # Corporate users without admin privileges cannot subscribe
            logger.info(f"This user is a {user.role_name} and cannot subscribe to a corporate plan.")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only corporate admins can subscribe to corporate plans."
            )
        elif not subscription.is_corporate:
            logger.info(f"This user is a {user.role_name} and cannot subscribe to a corporate plan.")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Corporate admins cannot subscribe to individual plans."
            )
    else:
        if subscription.is_corporate:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Individual users cannot subscribe to corporate plans."
            )

def initiate_payg_payment(email: str, top_up_amount: float):
    """
    Initiate a payment for PAYG, returning the checkout URL and token.
    """
    if top_up_amount is None or top_up_amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="A valid top-up amount is required for PAYG subscriptions."
        )
    logger.info(f"Initiating PAYG top-up of {top_up_amount} for user {email}")
    payment_response = initiate_payment(
        email=email,
        amount=top_up_amount
    )

    return {
        "url": payment_response.get("url"),
        "token": payment_response.get("token"),
    }