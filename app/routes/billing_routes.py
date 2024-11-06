from urllib import response
from fastapi import APIRouter, HTTPException, status, Depends, Response
from app.helpers import ApiResponse
from app.helpers.logging_config import get_logger
from ..schemas import ResponseSchema, BillingDetailsCreate, BillingDetailsUpdate, TokenDataSchema
from ..repositories.auth_repository import JWTBearer
from ..controllers.billing.billing_controller import (
    create_billing,
    get_billing,
    update_billing,
    delete_billing,
)
from app.repositories.auth_repository import get_current_user

router = APIRouter(prefix='/billing', tags=['Billing'])
logger = get_logger(__name__)

@router.post('/', response_model=ResponseSchema, dependencies=[Depends(JWTBearer())])
async def create_billing_route(billing: BillingDetailsCreate,response: Response, current_user: TokenDataSchema = Depends(get_current_user)) -> ResponseSchema:
    """Create a new billing account."""
    try:
        billing_info = await create_billing(billing, current_user)
        return ApiResponse.create_response(
            data=billing_info,
            message="Billing account created successfully.",
            status='success'
        )
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        return ApiResponse.create_response(
            status='error',
            message="An error occurred while creating the billing account."
        )


@router.get('/{user_id}', response_model=ResponseSchema, dependencies=[Depends(JWTBearer())])
async def get_billing_route( user_id: int, response: Response, current_user: TokenDataSchema = Depends(get_current_user)) -> ResponseSchema:
    """Retrieve billing account information for a user."""
    try:
        billing_info = await get_billing(user_id)
        return ApiResponse.create_response(
            data=billing_info,
            message="Billing account retrieved successfully.",
            status='success'
        )
    except HTTPException as e:
        response.status_code = e.status_code  # Set correct status code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        response.status_code = 500  # Set internal server error for unexpected errors
        return ApiResponse.create_response(
            status='error',
            message="An error occurred while retrieving the billing account."
        )

@router.put('/{user_id}', response_model=ResponseSchema, dependencies=[Depends(JWTBearer())])
async def update_billing_route(
    user_id: int,
    billing: BillingDetailsUpdate,
    current_user: TokenDataSchema = Depends(get_current_user)
) -> ResponseSchema:
    """Update an existing billing account."""
    try:
        updated_billing = await update_billing(user_id, billing, current_user)
        return ApiResponse.create_response(
            data=updated_billing,
            message="Billing account updated successfully.",
            status=str(status.HTTP_200_OK)
        )
    except HTTPException as e:
        response.status_code = e.status_code  # Set correct status code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        response.status_code = 500  # Set internal server error for unexpected errors
        return ApiResponse.create_response(
            status='error',
            message="An error occurred while retrieving the billing account."
        )


# @router.put('/{user_id}', response_model=ResponseSchema, dependencies=[Depends(JWTBearer())])
# async def update_billing_route(
#     user_id: int,
#     billing: BillingDetailsUpdate,
#     current_user: TokenDataSchema = Depends(get_current_user)
# ) -> ResponseSchema:
#     """Update an existing billing account."""
#     try:
#         updated_billing = await update_billing(user_id, billing, current_user)
#         return ApiResponse.create_response(
#             data=updated_billing,
#             message="Billing account updated successfully.",
#             status=str(status.HTTP_200_OK)
#         )
#     except HTTPException as e:
#         response.status_code = e.status_code
#         return ApiResponse.create_response(message=e.detail, status="error", data=e.detail)
#     except Exception as e:
#         logger.error(f"********************************")
#         logger.error(f"********************************")
#         logger.error(f"An unexpected error occurred: {e}")
#         logger.error(f"********************************")
#         return ApiResponse.create_response(
#             status=str(status.HTTP_500_INTERNAL_SERVER_ERROR),
#             message="An error occurred while updating the billing account.",
#             data=None
#         )

@router.delete('/{user_id}', response_model=ResponseSchema, dependencies=[Depends(JWTBearer())])
async def delete_billing_route(
    user_id: int, 
    current_user: TokenDataSchema = Depends(get_current_user)
) -> ResponseSchema:
    """Delete a billing account."""
    try:
        print("********************************")
        await delete_billing(user_id, current_user)
        return ApiResponse.create_response(
            data=None,
            message="Billing account deleted successfully.",
            status=str(status.HTTP_200_OK)
        )
    except HTTPException as e:
        logger.error(f"HTTP Exception: {e.detail}")
        raise e
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        return ApiResponse.create_response(
            status=str(status.HTTP_500_INTERNAL_SERVER_ERROR),
            message="An error occurred while deleting the billing account."
        )