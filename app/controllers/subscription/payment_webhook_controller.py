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
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid challenge")

    # Extract payment state and transaction details
    state = payload.get("state")
    transaction_id = payload.get("invoice_id")
    api_ref = payload.get("api_ref")

    logger.info(f"Payment state: {state} for transaction with ID : {transaction_id} and API ref: {api_ref}")

    # Update transaction status based on state
    if state == "COMPLETE":
        # TODO: Update transaction status in database here
        # TODO: Assign subscription to user
        # We need to use api_ref to check if the sub was PAYG or not possibly credit the wallet
        logger.info("Transaction marked as SUCCESSFUL")

    elif state == "FAILED":
        # TODO: Update transaction status in DB here
        failed_reason = payload.get("failed_reason", "Unknown")
        logger.warning(f"Transaction failed: {failed_reason}")
