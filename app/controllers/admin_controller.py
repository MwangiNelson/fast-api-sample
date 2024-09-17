from fastapi import Response, status

from ..repositories.user_repository import UserRepo
from ..schemas import AllUsersResponseSchema


async def all_users(response: Response):
    """
    Fetches all users in the database.

    Args:
        response (Response): The response object to return the users.

    Returns:
        List[AllUsersResponseSchema]: A list of all users in the database.
    """
    users = await UserRepo.get_all()
    response.status_code = status.HTTP_200_OK
    return [AllUsersResponseSchema.from_orm(user) for user in users]


