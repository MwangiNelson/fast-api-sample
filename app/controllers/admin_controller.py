from fastapi import Response, status

from ..repositories.admin_repository import AdminRepo
from ..schemas import AllUsersResponseSchema, CorporateSubscriptionSchema
from fastapi import HTTPException
from ..helpers.logging_config import get_logger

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


async def all_corperate_users(response: Response, verification_status) -> dict:
    """
    Fetches all corporate users in the database.

    Args:
        response (Response): The response object to return the users.

    Returns:
        List[AllUsersResponseSchema]: A list of all corporate users in the database.
    """
    users = await AdminRepo.get_corporates(verification_status)
    if not users:
        response.status_code = status.HTTP_404_NOT_FOUND
        raise HTTPException(status_code=404, detail="No corporate users found")
    
    users = [
        CorporateSubscriptionSchema(
            id=corporate.id if (corporate := user.corporate) else None,
            created_at=user.created_at,
            updated_at=user.updated_at,
            company_name=corporate.corporate_name if (corporate := user.corporate) else None,
            company_address=corporate.corporate_address if (corporate := user.corporate) else None,
            industry=corporate.industry if (corporate := user.corporate) else None,
            verification_status=corporate.verification_status if (corporate := user.corporate) else None,
            kyc_documents=[doc.file_path for doc in user.corporate.kyc_documents] if user.corporate and user.corporate.kyc_documents else []

        )
        for user in users

    ]
    return {"corporates": users}

