from datetime import datetime
from typing import List, Optional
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

async def upload_or_replace_kyc_document(
    file: UploadFile, 
    current_user: TokenDataSchema,
    document_type: Optional[DocumentType] = None,  # Document type is only required for POST
    existing_document: Optional[KycDocument] = None,  # Document is required for PUT
    overwrite: bool = False
):
    """
    Handles the upload or replacement of a KYC document for the current authenticated user's corporate entity.

    Args:
        file (UploadFile): The KYC document file to be uploaded.
        current_user (TokenDataSchema): The current user details decoded from the JWT token.
        document_type (DocumentType, optional): The type of document being uploaded (required for POST).
        existing_document (KycDocument, optional): The existing document to replace (required for PUT).
        overwrite (bool): Flag to allow overwriting an existing document.

    Returns:
        dict: Success message and details of the uploaded document.
    """
    try:
        # Fetch user and corporate details
        user = await UserRepo.get_by_id(current_user.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")
        
        corporate = await CorporateRepo.get_by_id(user.corporate_id)
        if not corporate:
            raise HTTPException(status_code=404, detail="Corporate details not found.")

        # Handles POST case: Checks if a document of the given type already exists
        if document_type:
            documents = await KycRepo.get_documents_by_corporate_id(user.corporate_id, db)
            existing_document = get_existing_document_or_raise(documents, document_type, overwrite)

        # Proceed with the file upload (either a new upload or replacing the current file)
        try:
            file_url = await GCPStorageService().save_file(
                file, 
                company_name=corporate.corporate_name, 
                overwrite=overwrite,
                existing_file_path=existing_document.file_path if existing_document else None
            )
            logger.info(f"File uploaded to Google Cloud Storage: {file_url}")
        except Exception as e:
            logger.error(f"Error uploading file to Google Cloud Storage: {e}")
            raise 

        # If the document exists (PUT)
        if existing_document:
            # Update existing document
            existing_document.file_path = file_url
            existing_document.updated_at = datetime.now()
            existing_document.status = DocumentStatus.PENDING
            await KycRepo.update(existing_document.id)
            logger.info(f"KYC document updated: {existing_document.id}")
        else:
            # For POST requests: Create a new KYC document record
            if document_type:
                new_kyc_doc = KycDocument(
                    corporate_id=user.corporate_id,
                    document_type=document_type,
                    file_path=file_url,
                    status=DocumentStatus.PENDING,
                    uploaded_by_user_id=user.id
                )
                await KycRepo.create(new_kyc_doc)

        return {
            "message": "Document uploaded successfully.",
            "file_url": file_url,
            "status": DocumentStatus.PENDING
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

async def delete_kyc_document( document_id: int, current_user):
    """
    Controller to delete a KYC document for a corporate admin.

    Args:
        response (Response): The HTTP response object.
        document_id (int): The ID of the document to delete.
        current_user: The current authenticated user object.

    Returns:
        ResponseSchema: A success message if the document is deleted.
    """
    try:
        # Fetch the existing KYC document by its ID
        existing_document = await KycRepo.get_by_id(document_id)
        if not existing_document:
            raise HTTPException(status_code=404, detail="KYC document not found.")
        
        # Ensure the document is not approved
        if existing_document.status == DocumentStatus.APPROVED:
            raise HTTPException(
                status_code=403, 
                detail="Approved KYC documents cannot be deleted."
            )

        # Ensure the current user has the right to delete this document
        if existing_document.uploaded_by_user_id != current_user.user_id:
            raise HTTPException(status_code=403, detail="You do not have permission to delete this document.")

        # Delete the document from GCS
        GCPStorageService().delete_file(existing_document.file_path)

        # Delete the document record from the database using BaseRepo's delete method
        await KycRepo.delete(document_id)

        logger.info(f"KYC document deleted: {document_id}")
        return {
            "message": "KYC document deleted successfully.",
            "status": "success"
        }
    except HTTPException as e:
        logger.error(f"An error occurred during KYC document deletion: {e}")
        raise
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred during KYC document deletion.")

def get_existing_document_or_raise(
    documents: List[KycDocument], 
    document_type: DocumentType, 
    overwrite: bool = False
) -> Optional[KycDocument]:
    """
    Helper function to get a document of a specific type from a list of documents.
    If a document exists and overwrite is False, raises an HTTPException.
    Otherwise, returns the existing document or None if it doesn't exist.

    Args:
        documents (List[KycDocument]): List of KYC documents for a corporate entity.
        document_type (DocumentType): The type of document to check.
        overwrite (bool): Flag to allow overwriting an existing document.

    Returns:
        Optional[KycDocument]: The existing KYC document if found, or None if it doesn't exist.

    Raises:
        HTTPException: Raised with status 400 if the document exists and overwrite is False.
    """
    existing_document = next((doc for doc in documents if doc.document_type == document_type), None)

    if existing_document and not overwrite:
        raise HTTPException(
            status_code=409,
            detail=f"{document_type.value} has already been uploaded."
        )

    return existing_document


#confirm file belongs to the user corporate entity
async def confirm_file_belongs_to_corporate(file_path: str, current_user: TokenDataSchema):
    """
    Confirm that a file belongs to the corporate entity of the current user.

    Args:
        file_path (str): The file path to check.
        current_user (TokenDataSchema): The current authenticated user.

    Raises:
        HTTPException: Raised with status 403 if the file does not belong to the user's corporate entity.
    """
    try:
        # Fetch user and corporate details
        user = await UserRepo.get_by_id(current_user.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")
        kyc = await KycRepo.get_documents_by_corporate_id(user.corporate_id, db)
        if not kyc or not any(doc.file_path == file_path for doc in kyc):
            raise HTTPException(status_code=404, detail="Kyc document not found.")
        return True
    except HTTPException as e:
        logger.error(f"HTTP error occurred while confirming file ownership: {e.detail}")
        raise
    except Exception as e:
        logger.error(f"Error occurred while confirming file ownership: {str(e)}")
        raise HTTPException(status_code=500, detail="An error occurred while confirming file ownership.")