from fastapi import APIRouter, Depends, HTTPException, Response, status
from app.controllers.subscription.subscription_controller import cancel_subscription, create_subscription_payment
from app.helpers.logging_config import get_logger
from app.helpers import ApiResponse
from app.helpers.responses.subscription_responses import (
    subscription_not_found_response,
    combined_success_response,
    non_recurring_not_supported_response,
    corporate_admin_individual_plan_response,
    individual_user_corporate_plan_response,
    payment_initiation_error_response,
    forbidden_access_response,
    unexpected_server_error_response,
    billing_info_missing_response,
    sub_conflict_response,
    unsubscribe_success_response,
    subscription_cancellation_error_responses
)
from app.repositories.auth_repository import get_current_user, role_permission_required
from app.schemas import ResponseSchema

router = APIRouter(prefix="/subscriptions", tags=["subscriptions"])

logger = get_logger(__name__)

@role_permission_required(["RegularUser", "CorporateAdmin"], "subscriptions", "purchase_own")
@router.post(
        "/{subscription_type_id}/pay",
        response_model=ResponseSchema,
        responses={
        **combined_success_response,
        **subscription_not_found_response,
        **forbidden_access_response,
        **corporate_admin_individual_plan_response,
        **individual_user_corporate_plan_response,
        **non_recurring_not_supported_response,
        **payment_initiation_error_response,
        **billing_info_missing_response,
        **sub_conflict_response,
        **unexpected_server_error_response},
        status_code=status.HTTP_200_OK,
        summary="Initiate Subscription Payment"
        )
async def create_subscription_with_payment(
    subscription_type_id: int,
    response: Response,
    current_user = Depends(get_current_user),
):
    """
    Route to initiate a payment for a subscription.
    """
    try:
        payment_result = await create_subscription_payment(subscription_type_id, current_user)

        return ApiResponse.create_response(
            message="Recurring subscription initiated successfully.",
            status="success",
            data={"setup_url": payment_result["setup_url"]}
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
    
@role_permission_required(["RegularUser", "CorporateAdmin"], "subscriptions", "cancel_own")
@router.post(
    "/{subscription_id}/unsubscribe",
    response_model=ResponseSchema,
    responses={
        **unsubscribe_success_response,
        **subscription_cancellation_error_responses,
        **subscription_not_found_response,
        **forbidden_access_response,
        **unexpected_server_error_response
    },
    status_code=status.HTTP_200_OK,
    summary="Cancel Subscription"
)
async def unsubscribe_from_subscription(
    subscription_id: int,
    response: Response,
    current_user = Depends(get_current_user),
):
    """
    Route to cancel an existing subscription.
    """
    try:
        result = await cancel_subscription(subscription_id, current_user)
        
        return ApiResponse.create_response(
            message="Subscription cancelled successfully.",
            status="success",
            data=result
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
        logger.error(f"An error occurred while cancelling subscription: {e}")
        return ApiResponse.create_response(
            message="An error occurred while cancelling subscription.",
            status="error"
        )