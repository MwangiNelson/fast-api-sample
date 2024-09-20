from app.controllers.corporate.payment_method_controller import add_payment_method, get_payment_methods
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Response, Form

from app.controllers.corporate.profile_controller import get_corporate_profile
from app.controllers.corporate.kyc_controller import upload_kyc_document
from app.helpers import ApiResponse
from app.helpers.responses.common_responses import common_responses
from app.helpers.logging_config import get_logger
from app.helpers.responses.corporate_admin.corporate_profile import profile_response
from app.helpers.responses.corporate_admin.payment_methods import payment_methods_response, payment_method_creation_response
from app.helpers.responses.corporate_admin.kyc_responses import kyc_upload_responses
from app.models.kyc_document import DocumentType
from app.repositories.auth_repository import corporate_admin_permission_required, get_current_user
from app.schemas import PaymentMethodCreateSchema, ResponseSchema, TokenDataSchema

logger = get_logger(__name__)

router = APIRouter(
    prefix="/corporate-admin",
    tags=["Corporate Admin"],
)

@router.post(
    "/kyc/upload",
    response_model=ResponseSchema,
    responses={**common_responses, **kyc_upload_responses},
    status_code=201,
    summary="Upload KYC document"
)
@corporate_admin_permission_required("corporate_documents", "upload_own")
async def upload_kyc(
    response: Response,
    file: UploadFile = File(...),
    document_type: DocumentType = Form(...),
    current_user: TokenDataSchema = Depends(get_current_user)
):
    """
    Endpoint to upload a KYC document for a corporate admin.

    Args:
        file (UploadFile): The KYC document file to be uploaded.
        current_user (BaseUserDataSchema): The current authenticated user object.

    Returns:
        ResponseSchema: Success message and details of the uploaded document.
    """
    try:
        # Perform the document upload
        upload_response = await upload_kyc_document(file, document_type, current_user)
        # Return a consistent response format
        return ApiResponse.create_response(
            message="KYC document uploaded successfully.",
            status="success",
            data=upload_response
        )
    except HTTPException as e:
        response.status_code = e.status_code
        logger.error(f"An error occurred during KYC document upload: {e}")
        # Convert HTTPException detail to a consistent response format
        return ApiResponse.create_response(
            message=str(e.detail),
            status="error",
            data=None
        )
    except Exception as e:
        response.status_code = 500
        logger.error(f"An unexpected error occurred: {e}")
        # Handle unexpected errors with a consistent response format
        return ApiResponse.create_response(
            message="An unexpected error occurred during registration.",
            status="error",
            data=None
        )


@router.get(
    "/profile",
    response_model=ResponseSchema,
    responses={**common_responses, **profile_response},
    summary="Get Corporate Profile",
    status_code=200,
)
@corporate_admin_permission_required("corporate", "read_own")
async def corporate_profile(
    response: Response,
    current_user: TokenDataSchema = Depends(get_current_user),
):
    """
    API route to fetch the corporate profile for the currently authenticated corporate admin.

    Args:
        current_user (TokenDataSchema): The current authenticated user's information.

    Returns:
        ResponseSchema: Success message and corporate profile details.
    """
    try:
        # Get the corporate profile from the controller function
        profile_data = await get_corporate_profile(current_user)
        profile_data = profile_data.model_dump()
        # Return a consistent response format
        return ApiResponse.create_response(
            message="Corporate profile fetched successfully.",
            status="success",
            data=profile_data
        )
    
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(
            message=str(e.detail),
            status="error",
            data=None
        )
    
    except Exception as e:
        response.status_code = 500
        return ApiResponse.create_response(
            message="An unexpected error occurred while fetching the corporate profile.",
            status="error",
            data=None
        )

@router.post(
    "/payment-methods",
    response_model=ResponseSchema,
    responses={**common_responses, **payment_method_creation_response},
    status_code=201,
    summary="Add Payment Method"
)
@corporate_admin_permission_required("billing", "update_billing_info_own")
async def create_payment_method(
    response: Response,
    payment_data: PaymentMethodCreateSchema,
    current_user: TokenDataSchema = Depends(get_current_user),
):
    """
    API route to add a payment method for the corporate.
    """
    try:
        payment_method = await add_payment_method(payment_data, current_user)
        return ApiResponse.create_response(
            message="Payment method added successfully.",
            status="success",
            data=payment_method
        )
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(
            message=str(e.detail),
            status="error",
            data=None
        )
    except Exception as e:
        response.status_code = 500
        return ApiResponse.create_response(
            message="An unexpected error occurred while adding the payment method.",
            status="error",
            data=None
        )


# Get Payment Methods
@router.get(
    "/payment-methods",
    responses={**common_responses, **payment_methods_response},
    response_model=ResponseSchema,
    status_code=200,
    summary="Get Payment Methods"
)
@corporate_admin_permission_required("billing", "view_own")
async def list_payment_methods(
    response: Response,
    current_user: TokenDataSchema = Depends(get_current_user),
):
    """
    API route to fetch all payment methods for the corporate.
    """
    try:
        payment_methods = await get_payment_methods(current_user)
        logger.info(f"Payment methods fetched successfully: {payment_methods}")
        return ApiResponse.create_response(
            message="Payment methods fetched successfully.",
            status="success",
            data={"Payment methods":payment_methods}
        )
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(
            message=str(e.detail),
            status="error",
            data=None
        )
    except Exception as e:
        response.status_code = 500
        return ApiResponse.create_response(
            message="An unexpected error occurred while fetching the payment methods.",
            status="error",
            data=None
        )