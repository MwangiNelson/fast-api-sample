from typing import Annotated
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Response, Body
from app.repositories.auth_repository import JWTBearer, admin_role_required

from ..schemas import ResponseSchema
from ..helpers.logging_config import get_logger
from ..helpers import ApiResponse
from ..controllers.user import subscription_controller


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