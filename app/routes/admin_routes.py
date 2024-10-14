from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Response, Body
from app.repositories.auth_repository import JWTBearer, admin_role_required
from ..schemas import AllUsersResponseSchema, ResponseSchema
from ..helpers.admin_responses import get_all_users_response, delete_corporate_response, get_corporate_kyc_documents_response
from ..controllers.admin.admin_controller import all_users, all_corporates, delete_corporate, get_corporate_kyc_documents
from ..helpers.admin_responses import get_all_users_response, get_corporate_kyc_documents_response
from ..controllers.admin.admin_controller import all_users, all_corporates, get_corporate_kyc_documents, delete_user
from ..helpers.logging_config import get_logger
from ..helpers import ApiResponse
from app.models.corporate import VerificationStatus
from app.utils.downloadfiles import download_kyc_document_service
from urllib.parse import unquote
from decouple import config
import mimetypes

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



@router.get('/download_kyc_document',
    status_code=status.HTTP_200_OK,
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
        # Call the service function to get the file data
        file_info = await download_kyc_document_service(file_url)

        # Create a response with the blob data and content type
        response = Response(content=file_info["data"], media_type=file_info["mime_type"])

        # Add Content-Disposition header to make the browser start a download
        response.headers["Content-Disposition"] = f"attachment; filename={file_info['filename']}"

        return response

    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        # Log and handle any unexpected errors
        logger.error(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred.")

#delete corporate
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

#list of kycdocs belonging to a corporate
@router.get('/corporate/{corporate_id}/kyc_documents',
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
