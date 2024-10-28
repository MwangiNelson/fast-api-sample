from fastapi import APIRouter, Request, HTTPException, status
from decouple import config
from app.helpers import ApiResponse
from app.helpers.logging_config import get_logger


logger = get_logger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

CHALLENGE_STRING = config("INTASEND_CHALLENGE_STRING")

@router.post("/intasend/transaction")
async def intasend_webhook(request: Request):
    try:
        payload = await request.json()
        logger.info(f"Webhook payload: {payload}")

        # Validates the challenge key from IntaSend
        challenge = payload.get("challenge")
        if not challenge or challenge != CHALLENGE_STRING:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid challenge")

        # Track the state of the payment
        state = payload.get("state")
        logger.info(f"Payment state: {state}")

        # Handle the state changes appropriately
        if state == "COMPLETE":
            # Payment was successful
            logger.info("Payment completed successfully.")
            # TODO: Update transaction status in database here
            # await update_transaction_status(transaction_id, "SUCCESSFUL")

        elif state == "FAILED":
            # TODO: Update transaction status in DB here
            logger.warning(f"Payment failed: {payload.get('failed_reason')}")

        return ApiResponse.create_response(
            message="Webhook received and processed.",
            status="success",
            data=None
        )

    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
