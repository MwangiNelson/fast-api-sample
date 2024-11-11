import uuid
from fastapi import HTTPException, status
from app.repositories.transaction_repository import TransactionRepo
from app.schemas import TokenDataSchema
# TODO: Import IntaSend service
# from app.services.intasend_service import initiate_payment
from app.helpers.logging_config import get_logger


logger = get_logger(__name__)

async def create_wallet_deposit(current_user: TokenDataSchema, amount: float):
    """
    Initiates a wallet deposit transaction and returns the checkout URL.
    """
    try:
        if amount <= 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid deposit amount. Amount must be positive."
            )
        
        current_user_id = current_user.user_id
        # Generates unique `api_ref` to track wallet deposits
        api_ref = f"WALLET_{uuid.uuid4()}"

        # Initiates payment using IntaSend
        # TODO: payment_url = initiate_payment(email=current_user.email, amount=amount, api_ref=api_ref)

        # Creates a pending transaction linked to this deposit
        transaction = await TransactionRepo.create(api_ref=api_ref, amount=amount)
        
        logger.info(f"Wallet deposit initiated for user {current_user_id} with amount {amount}. Transaction ID: {transaction}")

        # TODO: return {"payment_url": payment_url}

    except HTTPException as e:
        logger.error(f"HTTP error during wallet deposit: {e.detail}")
        raise
    except Exception as e:
        logger.error(f"An unexpected error occurred during wallet deposit: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An unexpected error occurred during wallet deposit."
        )
