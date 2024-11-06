from fastapi import APIRouter, Request, HTTPException, status
from decouple import config
from app.controllers.subscription.payment_webhook_controller import process_intasend_webhook
from app.helpers import ApiResponse
from app.helpers.logging_config import get_logger


logger = get_logger(__name__)

router = APIRouter(prefix="/webhooks", tags=["webhooks"])

CHALLENGE_STRING = config("INTASEND_CHALLENGE_STRING")


@router.post("/intasend/transaction")
async def intasend_webhook(request: Request):
    """
    Endpoint to receive and process IntaSend webhook events.
    
    Possible Errors (logged internally):
    - Missing or invalid `challenge` key in webhook payload.
    - Internal processing issues (e.g., missing transaction, wallet, or subscription records).
    """
    try:
        await process_intasend_webhook(request)
        # Responds with success regardless of internal processing outcome
        return ApiResponse.create_response(
            message="Webhook received and processed.",
            status="success",
            data=None
        )
    except Exception as e:
        # Logs the error but doesn't raise, to ensure the webhook acknowledges receipt
        logger.error(f"Error processing webhook: {str(e)}")
        return ApiResponse.create_response(
            message="Webhook received with processing errors.",
            status="error",
            data=None
        )
