from typing import Annotated
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Response, Body, Query
from app.repositories.auth_repository import JWTBearer, admin_role_required, get_current_user

from ..schemas import ResponseSchema, TokenDataSchema
from ..helpers.logging_config import get_logger
from ..helpers import ApiResponse
from ..controllers.user import subscription_controller
from ..helpers.responses import subscription_responses
from ..models.subscription import SubscriptionStatus


logger = get_logger(__name__)

router = APIRouter(prefix='/user', tags=['user'])

@router.get('/subscription-types',
    response_model=ResponseSchema,
    status_code=status.HTTP_200_OK,
    # dependencies= [Depends(JWTBearer())]
)
async def get_all_subscription_types(response: Response, is_corporate: Optional[bool] = None):
    """
    This route fetches all subscription types in the database.
    returns only active subscription types that are for users to subscribe to
    """

    try:
        
        data = await subscription_controller.get_all_subscription_types(is_corporate=is_corporate)
        if data["subscription_types"] == []:
            return ApiResponse.create_response(message="No subscription types found", status="success",data=None)

        #conert the subscription_types_data to a dictionary

        return ApiResponse.create_response(data=data,  message="All subscription types fetched successfully", status="success")
    except HTTPException as e:
        logger.error(f"An error occurred while fetching subscription types: {e}")
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error",data=None)
    except Exception as e:
        logger.error(f"THe following error occurred: {e}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(message="An error occurred while fetching subscription types", status="error",data=None)
    

#get all subscriptions belonging to a user
@router.get('/subscriptions',
            response_model=ResponseSchema,
            responses = {
                **subscription_responses.subscription_not_found_response,
                **subscription_responses.no_active_subscription_response,
                **subscription_responses.subscription_response,
                **subscription_responses.subscription_internal_server_error_response
            },
            status_code=status.HTTP_200_OK)
async def get_user_subscriptions_route(
    response: Response, 
    current_user: TokenDataSchema = Depends(get_current_user), 
    status: Optional[SubscriptionStatus] = Query(None)
):
    """
    This route fetches all subscriptions for the user making the request based on the status provided.

    Parameters:
    - status (Optional[SubscriptionStatus]): Filter for subscriptions based on their status. 
      If not provided, all subscriptions will be returned.

      - The SubscriptionStatus are:
        -active: Returns all active subscriptions.
        - inactive: Returns all inactive subscriptions.
        - cancelled: Returns all cancelled subscriptions.
        - expired: Returns all expired subscriptions.

    Responses:
    - 200: Returns a list of active subscriptions for the user.
    - 404: No subscriptions found for this user.
    - 500: An internal server error occurred while fetching subscriptions.

    Returns:
    - ResponseSchema: A schema containing the list of subscriptions or an error message.
    """
    try:
        data = await subscription_controller.get_user_subscriptions(current_user, status=status)
        if data["subscriptions"] == []:
            return ApiResponse.create_response(message="No subscriptions found for this user", status="success", data=None)

        return ApiResponse.create_response(data=data, message="All subscriptions fetched successfully", status="success")
    except HTTPException as e:
        logger.error(f"An error occurred while fetching active subscriptions: {e}")
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"The following error occurred: {e}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(message="An error occurred while fetching active subscriptions", status="error", data=None)
