from fastapi import HTTPException, UploadFile
from app.repositories.corporate_repository import CorporateRepo
from app.repositories.user_repository import UserRepo
from app.repositories.kyc_repository import KycRepo
from app.models.kyc_document import DocumentType, KycDocument, DocumentStatus
from app.helpers.logging_config import get_logger
from app.schemas import TokenDataSchema
from app.utils.file_handler import save_file_to_blob

logger = get_logger(__name__)

async def upload_kyc_document(file: UploadFile, document_type: DocumentType, current_user: TokenDataSchema):
    """
    Handles the upload of a KYC document for the current authenticated user's corporate entity.

    Args:
        file (UploadFile): The KYC document file to be uploaded.
        document_type (DocumentType): The type of the document being uploaded.
        current_user (TokenDataSchema): The current user details decoded from the JWT token.

    Returns:
        dict: Success message and details of the uploaded document.
    """
    try:
        # Fetch the full user details from the database, including the corporate ID
        user = await UserRepo.get_by_id(current_user.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        # Fetch the corporate details using the corporate ID
        corporate = await CorporateRepo.get_by_id(user.corporate_id)
        if not corporate:
            raise HTTPException(status_code=404, detail="Corporate details not found.")

        # Upload the file to Azure Blob Storage in a company-specific folder
        try:
            file_url = await save_file_to_blob(file, company_name=corporate.corporate_name)
            logger.info(f"File uploaded to Azure Blob Storage: {file_url}")
        except Exception as e:
            logger.error(f"Error uploading file to Azure: {e}")
            raise HTTPException(status_code=500, detail="Failed to upload the KYC document to Azure Blob Storage.")

        # Create a KYC document record in the database
        new_kyc_doc = KycDocument(
            corporate_id=user.corporate_id,
            document_type=document_type,
            file_path=file_url,
            status=DocumentStatus.PENDING,
            uploaded_by_user_id=user.id
        )

        # Save the new KYC document to the database
        await KycRepo.create(new_kyc_doc)

        # Return success response with the document details
        return {
            "id": new_kyc_doc.id,
            "file_name": new_kyc_doc.file_path,
            "status": new_kyc_doc.status,
            "uploaded_at": new_kyc_doc.created_at
        }

    except HTTPException as e:
        logger.error(f"HTTP error during KYC upload: {e.detail}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error during KYC upload: {e}")
        raise HTTPException(status_code=500, detail="An error occurred during KYC upload.")

from fastapi.responses import FileResponse

@router.get('/download_kyc_document', status_code=status.HTTP_200_OK)
async def download_kyc_document(response: Response, file_url: str, token: str = Depends(JWTBearer())):
    ...
    file_path = await download_file_from_url(url=file_url, download_path="kyc_documents")
    return FileResponse(file_path, media_type="application/octet-stream", filename=file_name)
