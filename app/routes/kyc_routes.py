# app/routers/kyc_router.py

from app.models.kyc_document import DocumentType
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status, Response, Form
from app.controllers.corporate.kyc_controller import upload_kyc_document
from app.helpers import ApiResponse
from app.helpers.logging_config import get_logger
from app.helpers.responses.kyc_responses import kyc_upload_responses
from app.repositories.auth_repository import corporate_admin_permission_required, get_current_user
from app.schemas import BaseUserDataSchema, ResponseSchema, TokenDataSchema

logger = get_logger(__name__)

router = APIRouter(
    prefix="/kyc",
    tags=["KYC"]
)

@router.post(
    "/upload",
    response_model=ResponseSchema,
    responses=kyc_upload_responses,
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
