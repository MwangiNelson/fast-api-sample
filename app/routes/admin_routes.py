from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status, Response, Body
from app.repositories.auth_repository import JWTBearer, admin_role_required

from ..schemas import AllUsersResponseSchema, ResponseSchema
from ..helpers.admin_responses import get_all_users_response
from ..controllers.admin.admin_controller import all_users, all_corporates
from ..helpers.logging_config import get_logger
from ..helpers import ApiResponse
from app.models.corporate import VerificationStatus
from app.utils.file_handler import download_file_from_url
from urllib.parse import unquote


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


from fastapi.responses import FileResponse

@router.get('/download_kyc_document', status_code=status.HTTP_200_OK)
async def download_kyc_document(response: Response, file_url: str, token: str = Depends(JWTBearer())):
    ...
    file_path = await download_file_from_url(url=file_url, download_path="kyc_documents")
    return FileResponse(file_path, media_type="application/octet-stream", filename=file_name)

# @router.get('/download_kyc_document',
#     response_model=ResponseSchema,
#     status_code=status.HTTP_200_OK,
#     dependencies=[Depends(admin_role_required)]
# )
# async def download_kyc_document(response: Response, file_url: str, token: str = Depends(JWTBearer())):
#     """
#     Fetches the KYC document from the database.
#     """
#     logger.info(f"Received request to download KYC document from URL: {file_url}")
#     file_url = unquote(file_url)
#     try:
#         await download_file_from_url(url=file_url, download_path="kyc_documents")
#         return ApiResponse.create_response(message="KYC document fetched successfully", status="success", data=None)
#     except HTTPException as e:
#         response.status_code = e.status_code
#         return ApiResponse.create_response(message=e.detail, status="error", data=None)
#     except Exception as e:
#         logger.error(f"An error occurred: {e}")
#         response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
#         return ApiResponse.create_response(message="An error occurred while fetching the KYC document", status="error", data=None)
