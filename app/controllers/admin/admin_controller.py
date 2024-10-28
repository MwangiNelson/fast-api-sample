from app.services.gcp_storage_service import GCPStorageService
from fastapi import Response, status
from fastapi import HTTPException
from app.config import db

from app.config import commit_rollback, db
from app.helpers.logging_config import get_logger
from app.models.kyc_document import DocumentStatus
from app.repositories.admin_repository import AdminRepo
from app.repositories.corporate_repository import CorporateRepo
from app.repositories.user_repository import UserRepo
from app.repositories.kyc_repository import KycRepo
from app.schemas import AllUsersResponseSchema, all_corporate_response, UpdateUserSchema


logger = get_logger(__name__)

async def all_users(response: Response) -> dict:
    """
    Fetches all users in the database.

    Args:
        response (Response): The response object to return the users.

    Returns:
        List[AllUsersResponseSchema]: A list of all users in the database.
    """
    users = await AdminRepo.get_user_corporate()
    if not users:
        response.status_code = status.HTTP_404_NOT_FOUND
        raise HTTPException(status_code=404, detail="No users found")
    
    users = [
        AllUsersResponseSchema(
            id=user.id,
            created_at=user.created_at,
            updated_at=user.updated_at,
            fname=user.fname,
            lname=user.lname,
            email=user.email,
            is_blocked=user.is_blocked,
            verified=user.verified,
            role=user.role.role_name if user.role else None,
            corporate=user.corporate.corporate_name if user.corporate else None,  # Updated this line
            corporate_id=user.corporate.id if user.corporate else None,
            # corporate=corporate.corporate_name if (corporate := user.corporate) else None,
            subscription_type=user.subscriptions[0].subscription_type.name if user.subscriptions else None
            )
        for user in users
    ]
    return {"users": users}


async def all_corporates(verification_status) -> dict:
    """
    Fetches all corporates objects and their kyc documents in the database.

    Args:
        verification_status (VerificationStatus): The verification status of the corporates to fetch e.g. PENDING
    Returns:
        a dict of all corporates objects and their kyc documents in the database : {"corporates": List[Corporate]}
    """
    corporates = await AdminRepo.get_corporates(verification_status)
    
    corporates = [
        all_corporate_response(
            id=corporate.id,
            company_name=corporate.corporate_name,
            company_address=corporate.corporate_address,
            verification_status=corporate.verification_status,
            industry=corporate.industry,
            created_at=corporate.created_at,
            updated_at=corporate.updated_at,
            kyc_documents=[doc.file_path for doc in corporate.kyc_documents]
        )
        for corporate in corporates
    ]
    return {"corporates": corporates}
    

async def update_kyc_document_status(document_id: int, new_status: DocumentStatus):
    """
    Updates the status of a KYC document and if rejected, updates the corporate verification status.

    Args:
        document_id (int): The ID of the KYC document to update.
        new_status (DocumentStatus): The new status of the document.

    Returns:
        dict: Response data to be returned by the route.
    """
    try:
        # Fetch the KYC Document
        kyc_document = await KycRepo.get_by_id(document_id)
        if not kyc_document:
            raise HTTPException(status_code=404, detail="KYC document not found")
        
        # Fetch the Corporate entity
        corporate = await CorporateRepo.get_by_id(kyc_document.corporate_id)
        if not corporate:
            raise HTTPException(status_code=404, detail="Corporate entity not found")

        # Update the KYC Document Status
        kyc_document.status = new_status
        await commit_rollback()
        await db.refresh(kyc_document)

        # Update corporate verification status based on the updated KYC document status
        await CorporateRepo.update_verification_status_based_on_kyc_documents(corporate)

        return {"message": "KYC document status updated successfully.", "status": "success"}

    except HTTPException as e:
        logger.error(f"HTTP Exception: {e.detail}")
        raise e
    except Exception as e:
        logger.error(f"Failed to update KYC document status: {str(e)}")
        raise HTTPException(status_code=500, detail="An error occurred while updating the KYC document status.")


async def delete_corporate(corporate_id: int) -> dict:
    """
    Deletes a corporate from the database.

    Args:
        corporate_id (int): The id of the corporate to delete.

    Returns:
        dict: A dictionary containing the message of the operation.
    """
    corporate = await CorporateRepo.get_by_id(corporate_id)
    if not corporate:
        raise HTTPException(status_code=404, detail=f"Corporate with id {corporate_id} not found")
    result = await AdminRepo.delete_corporate(corporate_id)
    return result

async def get_corporate_kyc_documents(corporate_id: int) -> dict:
    """
    Fetches all kyc documents for a corporate.

    Args:
        corporate_id (int): The id of the corporate to fetch kyc documents for.

    Returns:
        dict: A dictionary of all kyc documents for the corporate.
    """
    corporate = await KycRepo.get_documents_by_corporate_id(corporate_id, db)
    if not corporate:
        raise HTTPException(status_code=404, detail=f"No kyc documents found for corporate with id {corporate_id}")
    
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
            for kyc_doc in corporate
        ]
    }


async def update_user(user_id: int, user_data: UpdateUserSchema)-> dict:
    """
    Updates the role of a user.

    Args:
        user_id (int): The id of the user to update.
        user_data (UpdateUserSchema): The new role of the user.

    Returns:
        dict: A dictionary containing the message of the operation.
    """
    user = await UserRepo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail=f"User with id {user_id} not found")

    # Exclude None values from the data to be updated
    update_data = {k: v for k, v in user_data.dict().items() if v is not None}
    
    if not update_data:
        raise HTTPException(status_code=400, detail="No fields to update")

    # Call the repository to perform the update
    await UserRepo.update(user_id, **update_data)
   
    return {"message": "User updated successfully."}
async def delete_user(user_id: int) -> dict:
    """
    Deletes a user from the database.

    Args:
        user_id (int): The id of the user to delete.

    Returns:
        dict: A dictionary containing the status of the deletion.
    """
    await AdminRepo.delete_user(user_id)
    return {"message": "User deleted successfully"}



async def delete_kyc_document( document_id: int):
    """
    Controller to delete a KYC document for a corporate admin.
    Args:
        response (Response): The HTTP response object.
        document_id (int): The ID of the document to delete.
    Returns:
        ResponseSchema: A success message if the document is deleted.
    """
    try:
        # Fetch the existing KYC document by its ID
        existing_document = await KycRepo.get_by_id(document_id)
        if not existing_document:
            raise HTTPException(status_code=404, detail="KYC document not found.")
        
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

