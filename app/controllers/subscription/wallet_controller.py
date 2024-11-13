from datetime import datetime, timedelta, timezone
import uuid
from app.models.subscription import SubscriptionStatus
from app.repositories.billing_repository import BillingRepo
from app.repositories.subscription_repository import SubscriptionRepo
from fastapi import HTTPException, status
from app.models.transaction import TransactionStatus, TransactionType
from app.repositories.transaction_repository import TransactionRepo
from app.repositories.wallet_repository import WalletRepo
from app.schemas import TokenDataSchema
# TODO: Import IntaSend service
from app.services.intasend_service import initiate_payment
from app.helpers.logging_config import get_logger


logger = get_logger(__name__)

# async def create_wallet_deposit(current_user: TokenDataSchema, amount: float):
#     """
#     Initiates a wallet deposit transaction and returns the checkout URL.
#     """
#     try:
#         if amount <= 0:
#             raise HTTPException(
#                 status_code=status.HTTP_400_BAD_REQUEST,
#                 detail="Invalid deposit amount. Amount must be positive."
#             )
        
#         current_user_id = current_user.user_id
#         # Generates unique `api_ref` to track wallet deposits
#         api_ref = f"WALLET_{uuid.uuid4()}"

#         # Initiates payment using IntaSend
#         # TODO: payment_url = initiate_payment(email=current_user.email, amount=amount, api_ref=api_ref)

#         # Creates a pending transaction linked to this deposit
#         transaction = await TransactionRepo.create(api_ref=api_ref, amount=amount)
        
#         logger.info(f"Wallet deposit initiated for user {current_user_id} with amount {amount}. Transaction ID: {transaction}")

#         # TODO: return {"payment_url": payment_url}

#     except HTTPException as e:
#         logger.error(f"HTTP error during wallet deposit: {e.detail}")
#         raise
#     except Exception as e:
#         logger.error(f"An unexpected error occurred during wallet deposit: {str(e)}")
#         raise HTTPException(
#             status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             detail="An unexpected error occurred during wallet deposit."
#         )




async def create_wallet_deposit(current_user: TokenDataSchema, amount: float):
    """
    Initiates a wallet deposit transaction and returns the checkout URL.
    If the user does not have a wallet, it creates one.
    """
    try:
        if amount <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid deposit amount. Amount must be positive."
            )
        
        current_user_id = current_user.user_id if current_user.user_id else None
        corporate_id = current_user.corporate_id if current_user.corporate_id else None
        
        # Generates unique `api_ref` to track wallet deposits
        api_ref = f"WALLET_{uuid.uuid4()}"

        # Check if the user has a wallet, if not, create one
        wallet = await WalletRepo.get_or_create_wallet(user_id=current_user_id, corporate_id=corporate_id)

        billing_details = await BillingRepo.get_by_user_id(current_user.user_id, single=True)
        if not billing_details:
            raise HTTPException(status_code=404, detail="Billing details are required to subscribe.")

        # Check if user has a PayGo subscription and if not create one and set to inactive
        subscription_list = await SubscriptionRepo.get_by_user_id(current_user.user_id)

        # Extracting subscription IDs from the subscription objects
        subscription_ids = [sub.id for sub in subscription_list]  # {{ edit_1 }}

        sub_type_name = "corporate_payg" if corporate_id else "pay_as_you_go"
        payasyougo_subscription = await SubscriptionRepo.get_subscription_type_by_name(sub_type_name)

        # If the user does not have a PayGo subscription, create one
        if payasyougo_subscription.id not in subscription_ids:  # {{ edit_2 }}
            subscription = await SubscriptionRepo.create(
                user_id=current_user_id,
                subscription_type_id=payasyougo_subscription.id,
                billing_details_id=billing_details.id,
                start_date=datetime.now(timezone.utc),
                end_date=datetime.now(timezone.utc) + timedelta(days=payasyougo_subscription.duration_in_days),
                status=SubscriptionStatus.INACTIVE
            )
        else:
            # If the subscription already exists, retrieve it
            subscription = next(sub for sub in subscription_list if sub.id == payasyougo_subscription.id)

        # Initiates payment using IntaSend
        payment_url = initiate_payment(email=current_user.email, amount=amount, api_ref=api_ref)

        # Creates a pending transaction linked to this deposit
        transaction = await TransactionRepo.create(
            api_ref=api_ref,
            amount=amount,
            wallet_id=wallet.id,
            billing_details_id=billing_details.id,
            type=TransactionType.CREDIT.value,
            status=TransactionStatus.PENDING.value,
            subscription_id=subscription.id if subscription else None  # Handle case where subscription might be None
        )
        
        logger.info(f"Wallet deposit initiated for user {current_user_id} with amount {amount}. Transaction ID: {transaction}")

        return {"payment_url": payment_url}

    except HTTPException as e:
        logger.error(f"HTTP error during wallet deposit: {e.detail}")
        raise
    except Exception as e:
        logger.error(f"An unexpected error occurred during wallet deposit: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during wallet deposit."
        )