from fastapi import Request, HTTPException, status
from decouple import config
from app.helpers.logging_config import get_logger
from app.models.transaction import TransactionStatus
from app.repositories.transaction_repository import TransactionRepo
from app.repositories.wallet_repository import WalletRepo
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
        transaction = await TransactionRepo.get_by_api_ref(api_ref)
        if not transaction:
            #raise a 404 error if the transaction is not found
            logger.error(f"Transaction with api_ref {api_ref} not found.")
            raise HTTPException(status_code=404, detail=f"Transaction with api_ref {api_ref} not found.")
        else:
            if api_ref.startswith("WALLET_"):
                # Fetch the user’s wallet and update balance
                await WalletRepo.update_wallet_balance(transaction.wallet_id, amount)
                
                #activate the subscription 
                await assign_subscription_from_transaction(transaction)
                # Update transaction status to "SUCCESSFUL" and add `invoice_id` for tracking
                await update_transaction_status(transaction.id, TransactionStatus.SUCCESSFUL.value, transaction_id)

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