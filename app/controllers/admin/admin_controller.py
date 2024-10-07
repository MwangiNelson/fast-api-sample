from fastapi import Response, status
from fastapi import HTTPException

from ...repositories.admin_repository import AdminRepo
from ...repositories.corporate_repository import CorporateRepo
from ...repositories.user_repository import UserRepo
from ...schemas import AllUsersResponseSchema,all_corporate_response
from ...helpers.logging_config import get_logger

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
    #delete corporate users
    await AdminRepo.delete_user_by_corporate(corporate_id)
    #delete corporate
    result = await AdminRepo.delete_corporate(corporate_id)
    return result
