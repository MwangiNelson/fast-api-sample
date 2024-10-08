from fastapi import Response, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import db, commit_rollback
from app.helpers.logging_config import get_logger
from app.models.corporate import VerificationStatus
from app.models.kyc_document import DocumentStatus
from app.repositories.corporate_repository import CorporateRepo
from app.repositories.kyc_repository import KycRepo

from ..repositories.admin_repository import AdminRepo
from ..schemas import AllUsersResponseSchema, TokenDataSchema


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
    
    users= [
        AllUsersResponseSchema(
            id=user.id,
            created_at=user.created_at,
            updated_at=user.updated_at,
            fname=user.fname,
            lname=user.lname,
            email=user.email,
            verified=user.verified,
            role=user.role.role_name if user.role else None,
            corporate=corporate.name if (corporate := user.corporate) else None,
            subscription_type=user.subscriptions[0].subscription_type.name if user.subscriptions else None
        )
        for user in users
    ]
    return {"users": users}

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

