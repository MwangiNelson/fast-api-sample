from datetime import datetime, timedelta, timezone
from fastapi import Request, HTTPException, status
from decouple import config
from app.helpers.logging_config import get_logger
from app.models.transaction import TransactionStatus
from app.repositories.subscription_repository import SubscriptionRepo
from app.repositories.subscription_type_repo import SubscriptionTypeRepo
from app.repositories.transaction_repository import TransactionRepo
from app.utils.subscription.subscription_utils import assign_subscription_from_transaction, update_transaction_status

logger = get_logger(__name__)

CHALLENGE_STRING = config("INTASEND_CHALLENGE_STRING")

async def process_intasend_webhook(request: Request):
    
    payload = await request.json()
    logger.info(f"Webhook payload: {payload}")

    # Validate challenge key from IntaSend
    challenge = payload.get("challenge")
    if not challenge or challenge != config("INTASEND_CHALLENGE_STRING"):
        logger.error("Invalid challenge key in webhook payload")

    # Extract payment state and transaction details
    state = payload.get("state")
    transaction_id = payload.get("invoice_id")
    api_ref = payload.get("api_ref")
    amount = float(payload.get("value", 0))

    logger.info(f"Payment state: {state} for transaction with ID: {transaction_id} and API ref: {api_ref}")

    if state == "COMPLETE":
        # Fetch the transaction by `api_ref` from the database
        transaction = await TransactionRepo.get_by_api_ref(api_ref)
        if not transaction:
            logger.error(f"Transaction with api_ref {api_ref} not found.")
            # Log and return to prevent disruption but skip further processing
        else:
            if api_ref.startswith("WALLET_"):
                # TODO: Fetch the user’s wallet and update balance
                wallet = None  # Placeholder for wallet
                if wallet:
                    # TODO: Increase wallet balance by `amount`
                    logger.info(f"Wallet balance updated with {amount} for user ID {transaction.user_id}")
                else:
                    logger.error(f"Wallet not found for user ID {transaction.user_id}")

            elif api_ref.startswith("SUB_"):
                # Assign the subscription using the new utility
                await assign_subscription_from_transaction(transaction)

            # Update transaction status to SUCCESSFUL
            await update_transaction_status(transaction.id, TransactionStatus.SUCCESSFUL.value, invoice_id=transaction_id)
                
    elif state == "FAILED":
        # Handle failed transactions
        await update_transaction_status(transaction.id, TransactionStatus.FAILED.value)
        failed_reason = payload.get("failed_reason", "Unknown")
        logger.warning(f"Transaction {api_ref} failed: {failed_reason}")
    # Always returns a 200 OK status to acknowledge receipt of the webhook
    return {"status": "received"}