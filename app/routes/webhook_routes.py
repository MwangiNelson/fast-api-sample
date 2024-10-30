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
    try:
        await process_intasend_webhook(request)
        return ApiResponse.create_response(
            message="Webhook received and processed.",
            status="success",
            data=None
        )
    except HTTPException as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        logger.error(f"Error processing webhook: {str(e)}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))
