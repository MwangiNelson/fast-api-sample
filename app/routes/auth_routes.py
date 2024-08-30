from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status

from ..controllers.auth_controller import register_regular_user, login_user
from ..schemas import RegisterUser, RegisterResponseSchema, LoginResponseSchema, LoginSchema

router = APIRouter(prefix='/auth', tags=['auth'])

@router.post('/register', response_model=RegisterResponseSchema, status_code=status.HTTP_201_CREATED)
async def register(user: Annotated[RegisterUser, Depends()]):
    """
    Register route to create a new regular user.
    This route uses the register_regular_user function from the auth controller to handle user registration.
    

    Args:
    
        user: RegisterRegularUser - A validated user schema from the request body.


    Returns:
        RegisterResponseSchema: The details of the registered user.
    """
    try:
        return await register_regular_user(user)
    except HTTPException as e:
        raise e
    except Exception as e:
        # Handle any unexpected errors gracefully and log if necessary
        raise HTTPException(status_code=500, detail="An unexpected error occurred during registration.")


@router.post('/login', response_model=LoginResponseSchema, status_code=status.HTTP_200_OK)
async def login(user: Annotated[LoginSchema, Depends()]):
    """
    Login route to authenticate a user.
    This route uses the login_user function from the auth controller to handle user login.

    Args:
        user: LoginSchema - A validated user schema from the request body.

    Returns:
        LoginResponseSchema: The details of the authenticated user.
    """
    return await login_user(user)
    # try:
    #     return await login_user(user)
    # except HTTPException as e:
    #     raise e
    # except Exception as e:
    #     # Handle any unexpected errors gracefully and log if necessary
    #     raise HTTPException(status_code=500, detail="An unexpected error occurred during login.")