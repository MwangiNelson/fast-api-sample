from typing import Optional
from app.services.gcp_storage_service import GCPStorageService
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, UploadFile, File, Response, Form, status

from app.controllers.corporate.corporate_user_controller import create_corporate_user, delete_corporate_user, list_corporate_users
from app.controllers.corporate.profile_controller import get_corporate_profile
from app.controllers.corporate.kyc_controller import delete_kyc_document, list_kyc_documents, upload_or_replace_kyc_document, confirm_file_belongs_to_corporate
from app.controllers.corporate.payment_method_controller import add_payment_method, delete_existing_payment_method, get_payment_methods, update_existing_payment_method
from app.helpers import ApiResponse
from app.helpers.admin_responses import block_user_response, unblock_user_response
from app.helpers.responses.common_responses import common_responses
from app.helpers.logging_config import get_logger
from app.helpers.responses.corporate_admin.corporate_profile import profile_response
from app.helpers.responses.corporate_admin.payment_methods import payment_methods_response, payment_method_creation_response, payment_method_update_response, payment_method_not_found_response, payment_method_deletion_response
from app.helpers.responses.corporate_admin.kyc_responses import kyc_upload_responses, kyc_replace_responses, kyc_delete_responses, kyc_download_responses
from app.helpers.responses.corporate_admin.delete_user import not_found_response
from app.models.kyc_document import DocumentType
from app.repositories.auth_repository import corporate_admin_permission_required, get_current_user
from app.repositories.kyc_repository import KycRepo
from app.repositories.user_repository import UserRepo
from app.schemas import CorporateUserCreateSchema, PaymentMethodCreateSchema, ResponseSchema, TokenDataSchema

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
        document_type (DocumentType): The type of document being uploaded.
        current_user (TokenDataSchema): The current authenticated user object.

    Returns:
        ResponseSchema: Success message and details of the uploaded document.
    """
    try:
        # Perform the document upload
        upload_response = await upload_or_replace_kyc_document(file, current_user, document_type=document_type)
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

@router.put(
    "/kyc/upload/{document_id}",
    response_model=ResponseSchema,
    responses={**common_responses, **kyc_replace_responses},
    status_code=200,
    summary="Update KYC document"
)
@corporate_admin_permission_required("corporate_documents", "update_own")
async def replace_kyc_document(
    response: Response,
    document_id: int,
    file: UploadFile = File(...),
    current_user: TokenDataSchema = Depends(get_current_user)
):
    """
    Endpoint to replace an existing KYC document for a corporate admin.

    Args:
        document_id (int): The ID of the document being replaced.
        file (UploadFile): The new KYC document file to be uploaded.
        current_user (TokenDataSchema): The current authenticated user object.

    Returns:
        ResponseSchema: Success message and details of the replaced document.
    """
    try:
        # Fetch the existing KYC document by its ID
        existing_document = await KycRepo.get_by_id(document_id)
        if not existing_document:
            raise HTTPException(status_code=404, detail="KYC document not found.")
        
        # Ensure the current user has the right to update this document
        if existing_document.uploaded_by_user_id != current_user.user_id:
            raise HTTPException(status_code=403, detail="You do not have permission to replace this document.")

        # Perform the document replacement with overwrite=True
        upload_response = await upload_or_replace_kyc_document(
            file, 
            current_user, 
            existing_document=existing_document,
            overwrite=True
        )
    
        return ApiResponse.create_response(
            message="KYC document updated successfully.",
            status="success",
            data=upload_response
        )
    except HTTPException as e:
        response.status_code = e.status_code
        logger.error(f"An error occurred during KYC document replacement: {e}")
        return ApiResponse.create_response(
            message=str(e.detail),
            status="error",
            data=None
        )
    except Exception as e:
        response.status_code = 500
        logger.error(f"An unexpected error occurred: {e}")
        return ApiResponse.create_response(
            message="An unexpected error occurred during KYC document replacement.",
            status="error",
            data=None
        )
    
@router.delete(
    "/kyc/delete/{document_id}",
    responses={**common_responses, **kyc_delete_responses},
    status_code=200,
    summary="Delete KYC document"
)
@corporate_admin_permission_required("corporate_documents", "delete_own")
async def delete_kyc_route(
    response: Response,
    document_id: int,
    current_user=Depends(get_current_user)
):
    """
    Route to delete a KYC document for a corporate admin.

    Args:
        document_id (int): The ID of the document to be deleted.
        current_user (TokenDataSchema): The authenticated user.

    Returns:
        ResponseSchema: A response schema indicating success or failure.
    """
    try:
        # Calls the controller function to delete the KYC document
        await delete_kyc_document(document_id, current_user)
        return ApiResponse.create_response(
            message="KYC document deleted successfully.",
            status="success",
            data=None
        )
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"An unexpected error occurred while deleting the KYC document: {e}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(
            message="An unexpected error occurred while deleting the KYC document.",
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
@corporate_admin_permission_required("billing", "create_billing_info_own")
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


@router.put(
    "/payment-methods/{method_id}",
    responses= {**common_responses, **payment_method_update_response, **payment_method_not_found_response},
    response_model=ResponseSchema,
    status_code=status.HTTP_200_OK,
    summary="Update Payment Method"
)
@corporate_admin_permission_required("billing", "update_billing_info_own")
async def update_payment_method(
    response: Response,
    method_id: int,
    payment_data: PaymentMethodCreateSchema,
    current_user: TokenDataSchema = Depends(get_current_user)
):
    """
    API route to update an existing payment method for the corporate.
    
    Args:
        method_id (int): The ID of the payment method to be updated.
        payment_data (PaymentMethodCreateSchema): The new payment method data.
        current_user (TokenDataSchema): The authenticated corporate admin user.
        
    Returns:
        ResponseSchema: A success message with the updated payment method.
    """
    try:
        updated_payment_method = await update_existing_payment_method(method_id, payment_data, current_user)
        return ApiResponse.create_response(
            message="Payment method updated successfully.",
            status="success",
            data=updated_payment_method
        )
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=str(e.detail), status="error", data=None)
    except Exception as e:
        return ApiResponse.create_response(
            message="An unexpected error occurred while updating the payment method.",
            status="error",
            data=None
        )
    
@router.delete(
    "/payment-methods/{method_id}",
    responses={**common_responses, **payment_method_deletion_response, **payment_method_not_found_response},
    response_model=ResponseSchema,
    status_code=status.HTTP_200_OK,
    summary="Delete Payment Method"
)
@corporate_admin_permission_required("billing", "delete_billing_info_own")
async def delete_payment_method(
    response: Response,
    method_id: int,
    current_user: TokenDataSchema = Depends(get_current_user)
):
    """
    API route to delete an existing payment method for the corporate.
    
    Args:
        method_id (int): The ID of the payment method to be deleted.
        current_user (TokenDataSchema): The authenticated corporate admin user.
        
    Returns:
        ResponseSchema: A success message confirming the deletion.
    """
    try:
        await delete_existing_payment_method(method_id, current_user)
        return ApiResponse.create_response(
        message="Payment method deleted successfully.",
        status="success",
        data=None
    )
        
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=str(e.detail), status="error", data=None)
    except Exception as e:
        # Handle unexpected errors and return a 500 response
        logger.error(f"Unexpected error occurred while deleting payment method: {e}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(
            message="An unexpected error occurred while deleting the payment method.",
            status="error",
            data=None
        )

@router.post(
    "/corporate-users",
    responses={**common_responses},
    response_model=ResponseSchema,
    status_code=status.HTTP_201_CREATED,
    summary="Create Corporate User"
)
@corporate_admin_permission_required("user_management", "create_own")
async def add_corporate_user(
    response: Response,
    background_tasks: BackgroundTasks,
    user_data: CorporateUserCreateSchema,
    current_user: TokenDataSchema = Depends(get_current_user),
    
):
    """
    Route for creating a new corporate user.

    Args:
        user_data (CorporateUserCreateSchema): User data for creating the corporate user.
        current_user (TokenDataSchema): The authenticated corporate admin user.

    Returns:
        ResponseSchema: A response schema with the status and data of the created user.
    """
    try:
        user = await create_corporate_user(background_tasks, user_data, current_user)
        return ApiResponse.create_response(
            message="Corporate user created successfully.",
            status="success",
            data=user
        )
    except HTTPException as e:
        logger.error(f"An error occurred while creating the corporate user: {e}")
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"An unexpected error occurred while creating the corporate user: {e}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(
            message="An unexpected error occurred while creating the corporate user.",
            status="error",
            data=None
        )
    
@router.get(
    "/corporate-users",
    responses={**common_responses},
    response_model=ResponseSchema,
    status_code=status.HTTP_200_OK,
    summary="List Corporate Users"
)
@corporate_admin_permission_required("user_management", "read_own")
async def get_corporate_users(
    response: Response,
    verified: Optional[bool] = Query(None, description="Filter by verification status"),
    current_user: TokenDataSchema = Depends(get_current_user),
):
    """
    Route to list corporate users, optionally filtered by verification status.

    Args:
        verified (Optional[bool]): Query parameter to filter users by verification status.
        current_user (TokenDataSchema): The authenticated corporate admin.

    Returns:
        ResponseSchema: A list of corporate users, filtered by verification status if specified.
    """
    try:
        # Get corporate users with optional verification filter
        data = await list_corporate_users(current_user, verified)
        return ApiResponse.create_response(
            message=data["message"],
            status="success",
            data={"corporate_users": data["corporate_users"]}
        )
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        response.status_code = 500
        logger.error(f"An unexpected error occurred: {e}")
        return ApiResponse.create_response(
            message="An unexpected error occurred while fetching corporate users.",
            status="error",
            data=None
        )
    
@router.patch('/corporate-users/{user_id}/block', 
              response_model=ResponseSchema, 
              status_code=status.HTTP_200_OK, 
              responses={**block_user_response, **common_responses}, 
              summary="Block a corporate user")
@corporate_admin_permission_required("user_management", "update_own")
async def block_corporate_user(
    user_id: int,
    response: Response,
    current_user: TokenDataSchema = Depends(get_current_user),
):
    """
    Corporate admin route to block a user within the same corporate entity.
    """
    try:
        user = await UserRepo.get_by_id(user_id)
        if not user or user.corporate_id != current_user.corporate_id:
            raise HTTPException(status_code=404, detail="User not found.")
        user = await UserRepo.block_user(user_id)
        return ApiResponse.create_response(
            data={"user_id": user.id, "email": user.email, "is_blocked": user.is_blocked},
            message=f"User {user.email} has been blocked.",
            status="success"
        )
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(message="An error occurred while blocking the user", status="error", data=None)


@router.patch('/corporate-users/{user_id}/unblock', 
              response_model=ResponseSchema, 
              status_code=status.HTTP_200_OK, 
              responses={**unblock_user_response, **common_responses}, 
              summary="Unblock a corporate user")
@corporate_admin_permission_required("user_management", "update_own")
async def unblock_corporate_user(
    user_id: int,
    response: Response,
    current_user: TokenDataSchema = Depends(get_current_user),
):
    """
    Corporate admin route to unblock a user within the same corporate entity.
    """
    try:
        user = await UserRepo.get_by_id(user_id)
        if not user or user.corporate_id != current_user.corporate_id:
            raise HTTPException(status_code=404, detail="User not found.")
        user = await UserRepo.unblock_user(user_id)
        return ApiResponse.create_response(
            data={"user_id": user.id, "email": user.email, "is_blocked": user.is_blocked},
            message=f"User {user.email} has been unblocked.",
            status="success"
        )
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(message="An error occurred while unblocking the user", status="error", data=None)

@router.delete(
    "/corporate-users/{user_id}",
    responses={**common_responses, **not_found_response},
    response_model=ResponseSchema,
    status_code=status.HTTP_200_OK,
    summary="Delete Corporate User"
)
async def delete_user_route(
    response: Response,
    user_id: int,
    current_user: TokenDataSchema = Depends(get_current_user)
):
    """
    Route for deleting a corporate user.
    
    Args:
        user_id (int): The ID of the user to be deleted.
        current_user (TokenDataSchema): The authenticated corporate admin user.

    Returns:
        ResponseSchema: A response schema indicating success or failure.
    """
    try:
        await delete_corporate_user(user_id=user_id, corporate_id=current_user.corporate_id)
        return ApiResponse.create_response(
            message="User has been deleted successfully.",
            status="success",
            data=None
        )
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"An unexpected error occurred while deleting the user: {e}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(
            message="An unexpected error occurred while deleting the user.",
            status="error",
            data=None
        )


@router.get('/kyc_documents',
            responses={**common_responses},
            response_model=ResponseSchema,
            status_code=status.HTTP_200_OK,
            summary="List KYC documents")
@corporate_admin_permission_required("corporate_documents", "view_own")
async def list_kyc_documents_route(response: Response, current_user: TokenDataSchema = Depends(get_current_user)):
    """
    Route to list KYC documents based on the user's role.

    Args:
        current_user (TokenDataSchema): The current authenticated user.

    Returns:
        ResponseSchema: A list of KYC documents available for the user's role.
    """
    try:
        # Call the controller function to list the documents
        result = await list_kyc_documents(current_user)

        # Return a consistent response
        return ApiResponse.create_response(
            message=result['message'],
            status=result['status'],
            data={"kyc_documents": result['kyc_documents']}
        )

    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"Unexpected error occurred while listing KYC documents: {str(e)}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(message="An error occurred while listing KYC documents", status="error", data=None)
    


@router.get('/kyc_documents/download',
            responses={**common_responses, **kyc_download_responses},
            response_model=ResponseSchema,
            status_code=status.HTTP_200_OK,
            summary="Download KYC document")
@corporate_admin_permission_required("corporate_documents", "view_own")
async def download_kyc_document(response: Response, file_url: str, current_user: TokenDataSchema = Depends(get_current_user)):
    """
    Downloads the KYC document from Azure Blob Storage and returns it as a file download.
    
    Args:
        file_url (str): The URL of the file to download.
        
    Returns:
        Response: The file to download.
    """
    try:
        #ensure file belongs to the corporate
        await confirm_file_belongs_to_corporate(file_url, current_user)
        
        # Properly instantiate the GCPStorageService class
        gcp_storage_service = GCPStorageService()
        
        # Call the service function to get the file data
        file_info = await gcp_storage_service.download_file(file_url)

        # Create a response with the blob data and content type
        response = Response(content=file_info["data"], media_type=file_info["mime_type"])

        # Add Content-Disposition header to make the browser start a download
        response.headers["Content-Disposition"] = f"attachment; filename={file_info['filename']}"

        #make the response a dict with the file data
        return response
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(message="An error occurred while downloading the KYC document", status="error", data=None)
