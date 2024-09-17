from fastapi import Response, status

from ..repositories.user_repository import UserRepo
from ..schemas import AllUsersResponseSchema



async def all_users(response: Response) -> dict:
    """
    Fetches all users in the database.

    Args:
        response (Response): The response object to return the users.

    Returns:
        List[AllUsersResponseSchema]: A list of all users in the database.
    """
    users = await UserRepo.get_user_corporate()
    print(f"All The users are {users}")
    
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

