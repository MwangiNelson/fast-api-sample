from fastapi import Response, status

from ..repositories.admin_repository import AdminRepo
from ..schemas import AllUsersResponseSchema
from fastapi import HTTPException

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

async def all_corperate_users(response: Response) -> dict:
    """
    Fetches all corporate users in the database.

    Args:
        response (Response): The response object to return the users.

    Returns:
        List[AllUsersResponseSchema]: A list of all corporate users in the database.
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
