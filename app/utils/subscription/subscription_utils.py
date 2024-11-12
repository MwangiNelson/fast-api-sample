from datetime import datetime, timedelta, timezone
from fastapi import HTTPException, status
from app.models.subscription import Subscription
from app.models.transaction import Transaction
from app.repositories.subscription_repository import SubscriptionRepo
from app.repositories.subscription_type_repo import SubscriptionTypeRepo
from app.repositories.transaction_repository import TransactionRepo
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

async def assign_subscription_from_transaction(transaction: Transaction) -> Subscription:
    """
    Retrieves and assigns a subscription based on transaction details.
    """
    # Access the related subscription through the subscription_id
    if not transaction.subscription_id:
        logger.error("Transaction is missing a subscription_id.")
        raise HTTPException(status_code=400, detail="Transaction does not reference a subscription.")
    
    # Fetch the subscription type details to determine duration
    subscription = await SubscriptionRepo.get_by_id(transaction.subscription_id)
    if not subscription:
        logger.error(f"Subscription with ID {transaction.subscription_id} not found.")
        raise HTTPException(status_code=404, detail="Subscription not found.")
    
    # Fetch the subscription type details to determine duration
    subscription_type = await SubscriptionTypeRepo.get_by_id(subscription.subscription_type_id)
    if not subscription_type:
        logger.error(f"Subscription type with ID {subscription.subscription_type_id} not found.")
        raise HTTPException(status_code=404, detail="Subscription type not found.")

    # Calculate end date based on subscription duration
    start_date = datetime.now(timezone.utc)
    end_date = start_date + timedelta(days=subscription_type.duration_in_days)

    # Create and assign the subscription
    assigned_subscription = await SubscriptionRepo.create(
        user_id=subscription.user_id,
        subscription_type_id=subscription.subscription_type_id,
        billing_details_id=transaction.billing_details_id,
        start_date=start_date,
        end_date=end_date,
        status="ACTIVE"
    )
    logger.info(f"Subscription assigned successfully for user ID {subscription.user_id}")
    return assigned_subscription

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