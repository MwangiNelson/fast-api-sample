from fastapi import APIRouter, Depends, HTTPException, Response
from app.controllers.subscription.subscription_controller import create_subscription_payment
from app.helpers.logging_config import get_logger
from app.helpers import ApiResponse
from app.repositories.auth_repository import get_current_user

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])

logger = get_logger(__name__)

@router.post("/{subscription_type_id}/pay")
async def create_subscription_with_payment(
    subscription_type_id: int,
    response: Response,
    current_user = Depends(get_current_user),
):
    """
    Route to initiate a payment for a subscription.
    """
    try:
        payment_data = await create_subscription_payment(
            subscription_type_id, current_user
        )
        return ApiResponse.create_response(
            message="Payment initiated successfully.",
            status="success",
            data={"payment_data": payment_data}
        )
    except HTTPException as e:
        response.status_code = e.status_code
        logger.error(f"HTTP error: {e}")
        return ApiResponse.create_response(
            message=e.detail,
            status="error"
        )
    except Exception as e:
        response.status_code = 500
        logger.error(f"An error occurred while creating subscription payment: {e}")
        return ApiResponse.create_response(
            message="An error occurred while creating subscription payment.",
            status="error"
        )