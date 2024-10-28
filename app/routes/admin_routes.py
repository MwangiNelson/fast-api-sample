import mimetypes
from typing import Annotated
from urllib.parse import unquote

from decouple import config
from fastapi import APIRouter, Depends, HTTPException, status, Response, Body

from app.controllers.admin.admin_controller import all_users, all_corporates, update_kyc_document_status, delete_corporate, get_corporate_kyc_documents, delete_user, update_user, delete_kyc_document
from app.controllers.corporate.kyc_controller import list_kyc_documents
from app.helpers.admin_responses import kyc_document_status_update_response, get_all_users_response, delete_corporate_response, get_corporate_kyc_documents_response, dowload_kyc_document_response, update_user_response, kyc_delete_responses, block_user_response, unblock_user_response
from app.helpers import ApiResponse
from app.helpers.logging_config import get_logger
from app.helpers.responses.common_responses import common_responses
from app.models.corporate import VerificationStatus
from app.models.kyc_document import DocumentStatus
from app.repositories.auth_repository import JWTBearer, admin_permission_required, admin_role_required, get_current_user
from app.repositories.user_repository import UserRepo
from app.schemas import AllUsersResponseSchema, ResponseSchema, TokenDataSchema, UpdateUserSchema
from app.services.gcp_storage_service import GCPStorageService


logger = get_logger(__name__)

router = APIRouter(prefix='/admin', tags=['admin'])

@router.get('/users',
    response_model=ResponseSchema,
    status_code=status.HTTP_200_OK,
    responses=get_all_users_response,
    dependencies=[Depends(admin_role_required)]
)
async def get_all_users(response: Response, token: str = Depends(JWTBearer())):
    """
    This route fetches all users in the database.
    only users with admin privileges can access this route

    Args:

        response (Response): The response object to return the users.
        token (str): The token to verify the user's role.

    Returns:
        dict: A dictionary of all users in the database.
    """
    
    try:
        
        data = await all_users(response)
        if not data:
            return ApiResponse.create_response(message="No users found", status="success",data=None)

        #conert the users_data to a dictionary

        return ApiResponse.create_response(data=data,  message="All users fetched successfully", status="success")
    except HTTPException as e:
        logger.error(f"An error occurred while fetching users: {e}")
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error",data=None)
    except Exception as e:
        logger.error(f"THe following error occurred: {e}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(message="An error occurred while fetching users", status="error",data=None)


@router.get('/corporates',
    response_model=ResponseSchema,
    status_code=status.HTTP_200_OK,
    responses=get_all_users_response,
    dependencies=[Depends(admin_role_required)]
)
#takes in optional query parameters verified boolean  to filter out verified corporates
async def get_all_corporates(response: Response, token: str = Depends(JWTBearer()), verified: VerificationStatus = None):
    """
    This route fetches all corporates objects and their uploaded kyc documents in the database.
    only users with admin privileges can access this route

    Args: 
        token (str): The token to verify the user's role.
        verified (bool): The query parameter to filter out verified corporates.
            when set to True, only verified corporates are returned.
            when set to False, only unverified corporates are returned.
            when not set, all corporates are returned.

    Returns:
        dict: A dictionary of all corporates in the database.
    """
    try:
        data = await all_corporates(verification_status=verified)
        if not data['corporates']:
            return ApiResponse.create_response(message="No corporates found", status="success",data=None)
        return ApiResponse.create_response(data=data,  message="All corporates fetched successfully", status="success")
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error",data=None)
    except Exception as e:
        logger.error(f"THe following error occurred: {e}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(message="An error occurred while fetching corporates", status="error",data=None)


@router.get('/kyc_documents/download',
    status_code=status.HTTP_200_OK,
    responses=dowload_kyc_document_response,
    dependencies=[Depends(admin_role_required)]
)
async def download_kyc_document(response: Response, file_url: str, token: str = Depends(JWTBearer())):
    """
    Downloads the KYC document from Azure Blob Storage and returns it as a file download.
    
    Args:
        file_url (str): The URL of the file to download.
        token (str): JWT token for authentication.
        
    Returns:
        Response: The file to download.
    """
    try:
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


@router.get('/kyc_documents',
            response_model=ResponseSchema,
            responses={**common_responses},
            status_code=status.HTTP_200_OK,
            summary="List KYC documents")
@admin_permission_required("corporate_documents", "view")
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

@router.patch('/kyc_documents/{document_id}/update_status',
              responses={**common_responses, **kyc_document_status_update_response},
              response_model=ResponseSchema,
              status_code=status.HTTP_200_OK,
              summary="Update KYC document status")
@admin_permission_required("corporate_documents", "approve")
async def update_kyc_document_status_route(
    document_id: int,
    new_status: DocumentStatus,
    response: Response,
    current_user: TokenDataSchema = Depends(get_current_user)
):
    """
    Route for updating the status of a KYC document.
    
    Args:
        document_id (int): The ID of the KYC document to update.
        new_status (DocumentStatus): The new status of the document.
        token (str): JWT token for authentication.
        current_user (TokenDataSchema): The current authenticated user (for role validation).
    Returns:
        Standard response with the status of the operation.
    """
    try:
        # Call the controller function to handle the logic
        result = await update_kyc_document_status(document_id, new_status)
        return ApiResponse.create_response(data=None, message=result['message'], status=result['status'])
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"Unexpected error occurred: {str(e)}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(message="An error occurred while updating the KYC document status", status="error", data=None)
    
@router.delete('/corporates/{corporate_id}',
    response_model=ResponseSchema,
    status_code=status.HTTP_200_OK,
    responses=delete_corporate_response,
    dependencies=[Depends(admin_role_required)]
)
async def delete_corporate_route(response: Response, corporate_id: str, token: str = Depends(JWTBearer())):
    """
    This route deletes a corporate object from the database.
    only users with admin privileges can access this route

    Args:
        response (Response): The response object to return the users.
        corporate_id (str): The id of the corporate to delete.
        token (str): The token to verify the user's role.

    Returns:
    ResponseSchema: Includes the status, message, and response data.
    """
    try:
        # Call the service function to delete the corporate
        data = await delete_corporate(corporate_id)
        
        # Return the response
        return ApiResponse.create_response(data=data, message="Corporate deleted successfully", status="success")
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error",data=None)
    except Exception as e:
        logger.error(f"THe following error occurred: {e}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(message="An error occurred while deleting corporate", status="error",data=None)


@router.get('/corporates/{corporate_id}/kyc_documents',
    status_code=status.HTTP_200_OK,
    responses= get_corporate_kyc_documents_response,
    dependencies=[Depends(admin_role_required)]
)
async def get_corporate_kyc_documents_route(response: Response, corporate_id: int, token: str = Depends(JWTBearer())):
    """
    This route fetches all kyc documents uploaded by a corporate.
    only users with admin privileges can access this route

    Args:
        corporate_id (int): The id of the corporate whose kyc documents are to be fetched.
        token (str): The token to verify the user's role.

    Returns:
        dict: containing status, message and data(the ky documents attributes)
    """

    try:
        # Call the service function to get the kyc documents
        data = await get_corporate_kyc_documents(corporate_id)

        # Return the data as a response
        return ApiResponse.create_response(data=data, message="KYC documents fetched successfully", status="success")

    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        # Log and handle any unexpected errors
        logger.error(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred.")

@router.patch('/users/{user_id}',
              response_model=ResponseSchema,
    status_code=status.HTTP_200_OK,
    responses=update_user_response,
    dependencies=[Depends(admin_role_required)]
)
async def update_user_route(response: Response, user_id: int, user_data: UpdateUserSchema, token: str = Depends(JWTBearer())):
    try:
        # Call the service function to update the user
        data= await update_user(user_id, user_data)
        
        return ApiResponse.create_response(data=data, message="User updated successfully", status="success")
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error",data=None)
    except Exception as e:
        logger.error(f"THe following error occurred: {e}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(message=f"An error occurred while updating user: {e}", status="error",data=None)


@router.delete('/users/{user_id}',
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(admin_role_required)]
)
async def delete_user_route(response: Response, user_id: int, token: str = Depends(JWTBearer())):
    """
    This route deletes a user from the database.
    only users with admin privileges can access this route

    Args:
        user_id (int): The id of the user to be deleted.
        token (str): The token to verify the user's role.

    Returns:
        dict: containing status, message and data(the ky documents attributes)
    """
    try:
        # Call the service function to delete the user
        data = await delete_user(user_id)

        # Return the data as a response
        return ApiResponse.create_response(data=data, message="User deleted successfully", status="success")

    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        # Log and handle any unexpected errors
        logger.error(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred.")

@router.patch('/users/{user_id}/block', 
            response_model=ResponseSchema,
            status_code=status.HTTP_200_OK,
            responses=block_user_response,
            summary="Block a user")
@admin_permission_required("users", "update")
async def block_user(
    user_id: int,
    response: Response,
    current_user: TokenDataSchema = Depends(get_current_user)
):
    """
    Block a user by setting is_blocked to True.
    """
    try:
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
        logger.error(f"An unexpected error occurred: {str(e)}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(message="An error occurred while blocking the user", status="error", data=None)

@router.patch('/users/{user_id}/unblock', 
            response_model=ResponseSchema,
            status_code=status.HTTP_200_OK,
            responses=unblock_user_response,
            summary="Unblock a user")
@admin_permission_required("users", "update")
async def unblock_user(
    user_id: int, 
    response: Response, 
    current_user: TokenDataSchema = Depends(get_current_user)
):
    """
    Admin route to block a user by setting is_blocked to False.
    """
    try:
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
        logger.error(f"An unexpected error occurred: {str(e)}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(message="An error occurred while unblocking the user", status="error", data=None)

@router.delete('/corporates/kyc_document/{document_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    responses=kyc_delete_responses,
    dependencies=[Depends(admin_role_required)]
)
async def delete_kyc_document_route(response: Response, document_id: int, token: str = Depends(JWTBearer())):
    """
    This route deletes a kyc document from the database.
    only users with admin privileges can access this route

    Args:
        response (Response): The response object to return the users.
        document_id (int): The id of the kyc document to delete.
        token (str): The token to verify the user's role.

    Returns:
    ResponseSchema: Includes the status, message, and response data.
    """
    try:
        # Call the service function to delete the kyc document
        data = await delete_kyc_document(document_id)
        
        # Return the response
        return ApiResponse.create_response(data=data, message=data['message'], status=data['status'])
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error",data=None)
    except Exception as e:
        logger.error(f"THe following error occurred: {e}")
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        return ApiResponse.create_response(message="An error occurred while deleting kyc document", status="error",data=None)
