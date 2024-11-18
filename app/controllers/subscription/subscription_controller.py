from datetime import datetime, timedelta, timezone
import uuid
from app.config import db
from app.models.subscription import SubscriptionStatus
from app.models.transaction import TransactionType
from app.repositories.billing_repository import BillingRepo
from app.repositories.subscription_repository import SubscriptionRepo
from app.repositories.subscription_type_repo import SubscriptionTypeRepo
from app.repositories.transaction_repository import TransactionRepo
from app.repositories.wallet_repository import WalletRepo
from app.schemas import SubscriptionTypeEnum, TokenDataSchema
from app.services.intasend_service import initiate_payment
from app.helpers.logging_config import get_logger
from fastapi import HTTPException, status
from app.utils.subscription.subscription_utils import (
    handle_free_subscription,
    validate_subscription_access
)

logger = get_logger(__name__)


async def create_subscription_payment(subscription_type_id: int, current_user:TokenDataSchema, top_up_amount: float = None):
    """
    Initiates a payment for a subscription and returns the checkout URL and token.
    """
    try:
        # Fetch subscription type the user wants to subscribe to
        subscription_type = await SubscriptionTypeRepo.get_by_id(subscription_type_id)
        if not subscription_type:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Subscription type not found"
            )
        # Ensure non-PAYG subscription
        corporate_payg = SubscriptionTypeEnum.CORPORATE_PAYG.value
        individual_payg = SubscriptionTypeEnum.PAY_AS_YOU_GO.value
        if subscription_type.name in [corporate_payg, individual_payg]:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="PAYG subscription not supported here.")
        # Validates access based on user type and subscription type
        access_type = validate_subscription_access(current_user, subscription_type)

        # Check if the user already has an active subscription of the same type
        existing_subscriptions = await SubscriptionRepo.get_active_subscription(current_user.user_id)
        logger.info(f"Existing subscriptions: {existing_subscriptions}")
        # Handle free subscription separately
        if subscription_type.name.lower() == SubscriptionTypeEnum.FREE.value:
            return await handle_free_subscription(current_user, subscription_type, existing_subscriptions)

        # Check if user already has a subscription of the same type
        if any(sub.subscription_type_id == subscription_type.id for sub in existing_subscriptions):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You already have an active subscription of this type."
            )

        # Determine amount of chosen sub and user type
        amount = subscription_type.amount
        
        logger.info(f"Processing payment for user: {current_user.email}")
        
        # Retrieve or create billing and wallet details for the user
        billing_details = await BillingRepo.get_by_user_id(current_user.user_id, single=True)
        if not billing_details:
            raise HTTPException(status_code=404, detail="Billing details are required to subscribe.")
        
        wallet = await WalletRepo.get_or_create_wallet(
            user_id=current_user.user_id if access_type == "individual" else None,
            corporate_id=current_user.corporate_id if access_type == "corporate" else None
        )
        
        subscription = await SubscriptionRepo.create(
            user_id=current_user.user_id if access_type == "individual" else None,
            corporate_id=current_user.corporate_id if access_type == "corporate" else None,
            subscription_type_id=subscription_type.id,
            billing_details_id=billing_details.id,
            start_date=datetime.now(timezone.utc),
            end_date=datetime.now(timezone.utc) + timedelta(days=subscription_type.duration_in_days),
            status=SubscriptionStatus.PENDING.value
        )

        # Generate a unique reference for tracking the transaction
        api_ref = f"SUB_{uuid.uuid4()}"  # 'SUB_' prefix indicates this is a subscription payment

        # Create a pending transaction in the database
        transaction = await TransactionRepo.create(
            wallet_id=wallet.id,
            billing_details_id=billing_details.id,
            amount=amount,
            type=TransactionType.DEBIT.value,
            api_ref=api_ref,
            subscription_id=subscription.id
        )        

        # Initiate payment with IntaSend
        payment_response = initiate_payment(current_user.email, amount, api_ref)

        if not payment_response:
            logger.error("Failed to retrieve payment URL from IntaSend.")
            raise HTTPException(status_code=500, detail="Failed to initiate payment.")
        
        payment_url = payment_response.get("url")

        return {"payment_url": payment_url}
    
    except HTTPException as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    
    except Exception as e:
        logger.error(f"An error occurred while creating subscription payment: {e}")
        raise HTTPException(status_code=500, detail="An error occurred while creating subscription payment.")
    