from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, status

from app.models.subscription import Subscription, SubscriptionStatus
from app.models.subscription_type import SubscriptionType
from app.models.transaction import Transaction
from app.repositories.subscription_repository import SubscriptionRepo
from app.repositories.subscription_type_repo import SubscriptionTypeRepo
from app.repositories.transaction_repository import TransactionRepo
from app.schemas import SubscriptionTypeEnum, TokenDataSchema
from app.services.intasend_service import initiate_payment
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

def is_corporate_user(user:TokenDataSchema) -> bool:
    """Check if the user is associated with a corporate account."""
    return user.corporate_id is not None

def is_corporate_admin(user:TokenDataSchema) -> bool:
    """Check if the user has corporate admin privileges."""
    return user.role_name == "CorporateAdmin"

def validate_subscription_access(user: TokenDataSchema, subscription) -> str:
    """
    Ensures only eligible users can subscribe to the selected plan.
    Returns the type of subscription access ("corporate" or "individual").
    Raises HTTPException if access is not allowed.
    """
    if is_corporate_user(user):
        if not is_corporate_admin(user):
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
        return "corporate"
    else:
        if subscription.is_corporate:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Individual users cannot subscribe to corporate plans."
            )
        return "individual"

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

async def assign_subscription_from_transaction(transaction: Transaction) -> Subscription:
    """
    Activates and updates the subscription based on the transaction details.
    """
    if not transaction.subscription_id:
        logger.error("Transaction is missing a subscription_id.")
        raise HTTPException(status_code=400, detail="Transaction does not reference a subscription.")

    # Fetch the subscription to activate
    subscription = await SubscriptionRepo.get_by_id(transaction.subscription_id)
    if not subscription:
        logger.error(f"Subscription with ID {transaction.subscription_id} not found.")
        raise HTTPException(status_code=404, detail="Subscription not found.")

    # Fetch subscription type details for duration
    subscription_type = await SubscriptionTypeRepo.get_by_id(subscription.subscription_type_id)
    if not subscription_type:
        logger.error(f"Subscription type with ID {subscription.subscription_type_id} not found.")
        raise HTTPException(status_code=404, detail="Subscription type not found.")

    # Update subscription status and duration
    start_date = datetime.now(timezone.utc)
    end_date = start_date + timedelta(days=subscription_type.duration_in_days)

    # Update the existing subscription to ACTIVE with calculated dates
    updated_subscription = await SubscriptionRepo.update(
        id=subscription.id,
        start_date=start_date,
        end_date=end_date,
        status=SubscriptionStatus.ACTIVE.value
    )
    
    logger.info(f"Subscription activated successfully for user ID {subscription.user_id}")
    
    return updated_subscription


async def update_transaction_status(transaction_id, status, invoice_id=None):
    """
    Updates the transaction status and, if provided, adds the invoice ID.
    """
    update_data = {"status": status}
    if invoice_id:
        update_data["invoice_id"] = invoice_id

    await TransactionRepo.update(
        id=transaction_id,
        **update_data
    )
    logger.info(f"Transaction {transaction_id} updated to status {status}")

async def handle_free_subscription(
    current_user: TokenDataSchema, 
    subscription_type: SubscriptionType, 
    existing_subscriptions: list
):
    """
    Handles the logic for assigning free subscriptions.

    Args:
        current_user (TokenDataSchema): The user attempting the subscription.
        subscription_type (SubscriptionType): The type of subscription being requested.
        existing_subscriptions (list): The user's current active subscriptions.

    Returns:
        dict: A response indicating success for free subscription assignment.

    Raises:
        HTTPException: If the user already has an active free subscription.
    """
    if subscription_type.name != SubscriptionTypeEnum.FREE.value:
        raise ValueError("This function only handles free subscriptions.")

    try:
        # Assign the free subscription
        await SubscriptionRepo.assign_free_subscription(current_user.user_id)
        return {"payment_url": "FREE_SUBSCRIPTION"}
    except HTTPException as e:
        # Handle already existing free subscription
        if e.status_code == 409:
            raise HTTPException(
                status_code=400,
                detail="User already has an active free subscription."
            )
        raise
