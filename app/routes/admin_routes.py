from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status, Response, Body
from app.repositories.auth_repository import JWTBearer

from ..schemas import AllUsersResponseSchema
from ..controllers.admin_controller import all_users

router = APIRouter(prefix='/admin', tags=['admin'])

@router.get('/users', response_model=list[AllUsersResponseSchema], status_code=status.HTTP_200_OK)
async def get_all_users(response: Response = None):
    """
    Fetches all users in the database.

    Args:
        response (Response): The response object to return the users.

    Returns:
        List[AllUsersResponseSchema]: A list of all users in the database.
    """
    return await all_users(response)