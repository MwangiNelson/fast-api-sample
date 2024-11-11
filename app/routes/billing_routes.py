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
from app.repositories.auth_repository import get_current_user, role_permission_required

router = APIRouter(prefix='/billing', tags=['Billing'])
logger = get_logger(__name__)

@router.post('/', response_model=ResponseSchema, dependencies=[Depends(JWTBearer())])
@role_permission_required(["RegularUser", "CorporateAdmin"], "billing", "create_billing_info_own")
async def create_billing_route(billing: BillingDetailsCreate, response: Response, current_user: TokenDataSchema = Depends(get_current_user)) -> ResponseSchema:
    """
    Create a new billing account.
    args:
        billing (BillingDetailsCreate): The billing account information.
        response (Response): The response object.
        current_user (TokenDataSchema): The current user.
    Returns:
        ResponseSchema: The response schema object: status, message, and data.
        with data being the created billing account information.
    
    """
    try:
        billing_info = await create_billing(billing, current_user)
        billing_info = billing_info.model_dump()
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
@role_permission_required(["RegularUser", "CorporateAdmin"], "billing", "view_own")
async def get_billing_route( user_id: int, response: Response, current_user: TokenDataSchema = Depends(get_current_user)) -> ResponseSchema:
    """
    Retrieve billing account information for a user.
    
    Args:
        user_id (int): The ID of the user whose billing account is to be retrieved.
        response (Response): The response object.
        
        Returns:
        ResponseSchema: The response schema object: status, message, and data.
        with data being the billing account information.
    """
    try:
        billing_info = await get_billing(user_id)
        billing_info = billing_info.model_dump()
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
@role_permission_required(["RegularUser", "CorporateAdmin"], "billing", "update_billing_info_own")
async def update_billing_route(
    user_id: int,
    billing: BillingDetailsUpdate,
    response: Response,
    current_user: TokenDataSchema = Depends(get_current_user)
) -> ResponseSchema:
    """
    Update an existing billing account.
    Args:
        user_id (int): The ID of the user whose billing account is to be updated.
        billing (BillingDetailsUpdate): The updated billing account information.
        response (Response): The response object.

    Returns:
        ResponseSchema: The response schema object: status, message, and data.
        with data being the updated billing account information.
        """
    try:
        updated_billing = await update_billing(user_id, billing, current_user)
        updated_billing = updated_billing.model_dump()
        return ApiResponse.create_response(
            data=updated_billing,
            message="Billing account updated successfully.",
            status='success'
        )
    except HTTPException as e:
        response.status_code = e.status_code  # Set correct status code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        response.status_code = 500  # Set internal server error for unexpected errors
        return ApiResponse.create_response(
            status='error',
            message="An error occurred while updating the billing account."
        )


@router.delete('/{user_id}', response_model=ResponseSchema, dependencies=[Depends(JWTBearer())])
@role_permission_required(["RegularUser", "CorporateAdmin"], "billing", "delete_billing_info_own")
async def delete_billing_route(
    user_id: int,
    response: Response,
    current_user: TokenDataSchema = Depends(get_current_user)
) -> ResponseSchema:
    """Delete a billing account."""
    try:
        await delete_billing(user_id)
        return ApiResponse.create_response(
            data=None,
            message="Billing account deleted successfully.",
            status='success'
        )
    except HTTPException as e:
        response.status_code = e.status_code  # Set correct status code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        response.status_code = 500
        return ApiResponse.create_response(
            status='error',
            message="An error occurred while deleting the billing account."
        )
    