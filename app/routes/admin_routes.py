from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status, Response, Body
from app.repositories.auth_repository import JWTBearer, admin_role_required

from ..schemas import AllUsersResponseSchema, ResponseSchema
from ..helpers.admin_responses import get_all_users_response
from ..controllers.admin.admin_controller import all_users, all_corporates
from ..helpers.logging_config import get_logger
from ..helpers import ApiResponse
from app.models.corporate import VerificationStatus
from urllib.parse import unquote
from azure.storage.blob import BlobServiceClient
from azure.core.exceptions import ResourceNotFoundError
from decouple import config




import mimetypes

AZURE_CONNECTION_STRING = config("AZURE_CONNECTION_STRING")
CONTAINER_NAME = "amua-kyc-documents"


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
    logger.info(f"Received request to download KYC document from URL: {file_url}")
    file_url = unquote(file_url)
    
    try:
        # Initialize BlobServiceClient
        blob_service_client = BlobServiceClient.from_connection_string(AZURE_CONNECTION_STRING)

        # Create the blob path with company folder
        blob_path = '/'.join(file_url.split('/')[4:])  # Skip the first 4 parts of the URL

        # Get the blob client for the specific path
        blob_client = blob_service_client.get_blob_client(container=CONTAINER_NAME, blob=blob_path)
        
        # Try to download the blob data
        
        
        try:
            # Download the blob data
            data = blob_client.download_blob().readall()
            
            # Get the filename from the blob path
            filename = blob_path.split('/')[-1]
            
            # Guess the MIME type of the file based on its extension
            mime_type, _ = mimetypes.guess_type(filename)
            if mime_type is None:
                # Use a generic MIME type if the exact one can't be guessed
                mime_type = "application/octet-stream"
                
            # Create a response with the blob data and content type
            response = Response(content=data, media_type=mime_type)
            
            # Add Content-Disposition header to make the browser start a download
            response.headers["Content-Disposition"] = f"attachment; filename={filename}"
            
            return response
            
        except ResourceNotFoundError:
            raise HTTPException(status_code=404, detail="File not found")
        
    except Exception as e:
        logger.error(f"An error occurred: {e}")
        raise HTTPException(
            status_code=e.status_code if hasattr(e, 'status_code') else 500,
            detail= e.detail if hasattr(e, 'detail') else "Failed to download KYC document."
        )
    