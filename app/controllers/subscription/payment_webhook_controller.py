from app.repositories.transaction_repository import TransactionRepo
from app.repositories.wallet_repository import WalletRepo
from app.utils.subscription.subscription_utils import assign_subscription_from_transaction, update_transaction_status
from fastapi import Request, HTTPException, status
from decouple import config
from app.helpers.logging_config import get_logger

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
        # TODO: Fetch the transaction by `api_ref` from the database
        logger.info(f"**********Fetching transaction with api_ref {api_ref}**********")
        transaction = await TransactionRepo.get_by_api_ref(api_ref)

        if not transaction:
            #raise a 404 error if the transaction is not found
            raise HTTPException(status_code=404, detail=f"Transaction with api_ref {api_ref} not found.")

        # transaction = None  # Placeholder for the fetched transaction
        # if not transaction:
        #     logger.error(f"Transaction with api_ref {api_ref} not found.")
        #     # Log and return to prevent disruption but skip further processing

        else:
            if api_ref.startswith("WALLET_"):
                # TODO: Fetch the user’s wallet and update balance

                await WalletRepo.update_wallet_balance(transaction.wallet_id, amount)
                logger.info(f"Wallet balance updated with {amount} for wallet ID {transaction.wallet_id}")

                # Assign subscription if the transaction is linked to a subscription
                logger.info(f"Assigning subscription  for transaction {transaction}")
                await assign_subscription_from_transaction(transaction)
                logger.info(f"Subscription assigned for wallet ID {transaction.wallet_id}")

                #update the transaction status to successful
                await update_transaction_status(transaction.id, "SUCCESSFUL", transaction_id)
                logger.info(f"Transaction marked as SUCCESSFUL with invoice ID: {transaction_id}")

                #@TODO: remove the below code since we do not need to query the wallet as we are updating the wallet balance directly based on the transaction wallet_id
                # wallet = None  # Placeholder for wallet
                # if wallet:
                #     # TODO: Increase wallet balance by `amount`
                #     logger.info(f"Wallet balance updated with {amount} for user ID {transaction.user_id}")
                # else:
                #     logger.error(f"Wallet not found for user ID {transaction.user_id}")

            elif api_ref.startswith("SUB_"):
                # TODO: Assign the subscription to the user
                logger.info(f"Subscription assigned for user ID {transaction.user_id}")

            # TODO: Update transaction status to "SUCCESSFUL" and add `invoice_id` for tracking
            # Expected function should update both `status` and `invoice_id` fields in the transaction record
            logger.info(f"Transaction marked as SUCCESSFUL with invoice ID: {transaction_id}")

    elif state == "FAILED":
        # TODO: Fetch transaction by `api_ref` and mark as "FAILED"
        transaction = None  # Placeholder for transaction
        if transaction:
            # TODO: Set transaction status to "FAILED"
            failed_reason = payload.get("failed_reason", "Unknown")
            logger.warning(f"Transaction failed: {failed_reason}")
        else:
            logger.error(f"Transaction with api_ref {api_ref} not found.")

    # Always returns a 200 OK status to acknowledge receipt of the webhook
    return {"status": "received"}