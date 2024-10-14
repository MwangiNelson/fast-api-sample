from fastapi import HTTPException, UploadFile
from app.config import db
from app.repositories.corporate_repository import CorporateRepo
from app.repositories.user_repository import UserRepo
from app.repositories.kyc_repository import KycRepo
from app.models.kyc_document import DocumentType, KycDocument, DocumentStatus
from app.helpers.logging_config import get_logger
from app.schemas import TokenDataSchema, UserRole
from app.services.gcp_storage_service import GCPStorageService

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

        # Fetches the corporate details using the corporate ID
        corporate = await CorporateRepo.get_by_id(user.corporate_id)
        if not corporate:
            raise HTTPException(status_code=404, detail="Corporate details not found.")

        # Uploads the file to Google Cloud Storage in a company-specific folder
        try:
            file_url = await GCPStorageService().save_file(file, company_name=corporate.corporate_name)
            logger.info(f"File uploaded to Google Cloud Storage: {file_url}")
        except Exception as e:
            logger.error(f"Error uploading file to Google Cloud Storage: {e}")
            raise HTTPException(status_code=500, detail="Failed to upload the KYC document to Google Cloud Storage.")

        # Creates a KYC document record in the database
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

async def list_kyc_documents(current_user: TokenDataSchema):
    """
    List KYC documents based on the user's role.

    Args:
        current_user (TokenDataSchema): The current authenticated user.

    Returns:
        dict: A dictionary containing the list of KYC documents.
    """
    try:
        # If user is an Admin, list all KYC documents
        if current_user.role_name == UserRole.ADMIN.value:
            kyc_documents = await KycRepo.list_kyc_documents(db=db)
        
        # If user is a Corporate Admin, list only documents for their corporate
        elif current_user.role_name == UserRole.CORPORATE_ADMIN.value:
            kyc_documents = await KycRepo.list_kyc_documents(corporate_id=current_user.corporate_id, db=db)
        
        else:
            raise HTTPException(status_code=403, detail="You do not have permission to access this resource.")

        return {
        "kyc_documents": [
            {
                "id": kyc_doc.id,
                "document_type": kyc_doc.document_type,
                "corporate_id": kyc_doc.corporate_id,
                "file_path": kyc_doc.file_path,
                "status": kyc_doc.status.value,
                "uploaded_at": kyc_doc.created_at
            } 
            for kyc_doc in kyc_documents
        ],
        "message": "KYC documents fetched successfully.",
        "status": "success"
    }
    
    except HTTPException as e:
        logger.error(f"HTTP error occurred while fetching KYC documents: {e.detail}")

    except Exception as e:
        logger.error(f"Error occurred while fetching KYC documents: {str(e)}")
        raise HTTPException(status_code=500, detail="An error occurred while fetching KYC documents.")
