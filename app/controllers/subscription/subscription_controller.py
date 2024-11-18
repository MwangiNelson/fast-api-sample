from datetime import datetime, timedelta, timezone
import uuid
from app.config import commit_rollback, db
from app.models.subscription import SubscriptionStatus
from app.models.transaction import TransactionType
from app.repositories.billing_repository import BillingRepo
from app.repositories.subscription_repository import SubscriptionRepo
from app.repositories.subscription_type_repo import SubscriptionTypeRepo
from app.repositories.transaction_repository import TransactionRepo
from app.repositories.user_repository import UserRepo
from app.repositories.wallet_repository import WalletRepo
from app.schemas import SubscriptionTypeEnum, TokenDataSchema
from app.services.intasend_service import create_intasend_customer, create_intasend_plan, initiate_payment, subscribe_to_intasend_plan
from app.helpers.logging_config import get_logger
from fastapi import HTTPException, status
from app.utils.config.subscription_type_config import calculate_frequency_and_unit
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
        existing_subscriptions = await SubscriptionRepo.get_active_subscription(current_user.user_id)
        # Check if user already has a subscription of the same type
        if any(sub.subscription_type_id == subscription_type.id for sub in existing_subscriptions):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You already have an active subscription of this type."
            )
        
        if not subscription_type.is_recurring:
            logger.info(f"Non-recurring subscription detected. {subscription_type}")
            raise HTTPException(
                status_code=400, 
                detail="Non-recurring subscriptions are not handled by this endpoint."
            )

        # Validate user access
        access_type = validate_subscription_access(current_user, subscription_type)
        # Retrieve or create billing and wallet details for the user
        billing_details = await BillingRepo.get_by_user_id(current_user.user_id, single=True)
        if not billing_details:
            raise HTTPException(status_code=404, detail="Billing details are required to subscribe.")
        wallet = await WalletRepo.get_or_create_wallet(
            user_id=current_user.user_id if access_type == "individual" else None,
            corporate_id=current_user.corporate_id if access_type == "corporate" else None
        )
        user = await UserRepo.get_by_id(current_user.user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )

        # Ensure IntaSend customer exists
        if not user.intasend_customer_id:
            user.intasend_customer_id = await create_intasend_customer(
                email=user.email,
                first_name=user.fname,
                last_name=user.lname,
                reference=f"CUST_{user.id}"
            )
            await commit_rollback()

        # Ensure IntaSend plan exists
        if not subscription_type.intasend_plan_id:
            # Calculate frequency and unit based on duration
            frequency_data = calculate_frequency_and_unit(subscription_type.duration_in_days)
            
            subscription_type.intasend_plan_id = await create_intasend_plan(
                name=subscription_type.name,
                currency="KES",
                frequency=frequency_data["frequency"],
                frequency_unit=frequency_data["frequency_unit"],
                billing_cycles=12,
                amount=subscription_type.amount
            )
            await commit_rollback()

        # Subscribe user to IntaSend plan
        api_ref = f"SUB_{uuid.uuid4()}"  # Unique reference for tracking
        intasend_subscription = await subscribe_to_intasend_plan(
            customer_id=user.intasend_customer_id,
            plan_id=subscription_type.intasend_plan_id,
            reference=api_ref,
            start_date=datetime.now(timezone.utc).isoformat()
        )

        # Create subscription record in the database
        subscription = await SubscriptionRepo.create(
            user_id=user.id if access_type == "individual" else None,
            corporate_id=user.corporate_id if access_type == "corporate" else None,
            subscription_type_id=subscription_type.id,
            billing_details_id=billing_details.id,
            start_date=datetime.now(timezone.utc),
            end_date=datetime.now(timezone.utc) + timedelta(days=subscription_type.duration_in_days),
            status=SubscriptionStatus.PENDING.value,
            intasend_subscription_id=intasend_subscription["subscription_id"]
        )
        # Create a pending transaction in the database
        transaction = await TransactionRepo.create(
            wallet_id=wallet.id,
            billing_details_id=billing_details.id,
            amount=subscription_type.amount,
            type=TransactionType.DEBIT.value,
            api_ref=api_ref,
            subscription_id=subscription.id
        )

        # Return setup URL for user to complete payment
        return {"setup_url": intasend_subscription["setup_url"]}
    
    except HTTPException as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    
    except Exception as e:
        logger.error(f"An error occurred while creating subscription payment: {e}")
        raise HTTPException(status_code=500, detail="An error occurred while creating subscription payment.")
    