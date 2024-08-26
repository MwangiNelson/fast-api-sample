from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status

from ..controllers import auth_controller
from ..models.user import User


router = APIRouter(prefix='/auth', tags=['auth'])

@router.post('/login')
async def login(token: str = Depends(auth_controller.login)):
    """
    Login route to be used to authenticate a user
    """


@router.post('/register')
async def register(user: Annotated[User, Depends(auth_controller.register)]):
    """
    Register route to be used to create a new regular user:
    """
    return await auth_controller.register(user)