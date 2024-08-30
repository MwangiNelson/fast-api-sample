from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status

from ..controllers.auth_controller import register_regular_user
from ..helpers.responses import registration_responses, custom_http_exception
from ..schemas import RegisterUser, RegisterResponseSchema

router = APIRouter(prefix='/auth', tags=['auth'])

@router.post(
    '/register', 
    response_model=RegisterResponseSchema, 
    status_code=status.HTTP_201_CREATED,
    responses=registration_responses
)
async def register(user: Annotated[RegisterUser, Depends()]):
    """
    Register route to create a new regular user.
    This route uses the register_regular_user function from the auth controller to handle user registration.
    
    Args:
        user: RegisterUser - A validated user schema from the request body.

    Returns:
        RegisterResponseSchema: The details of the registered user.
    """
    try:
        return await register_regular_user(user)
    except HTTPException as e:
        # Custom error response format
        return custom_http_exception(e.status_code, e.detail)
    except Exception as e:
        # Handle any unexpected errors gracefully
        return custom_http_exception(500, "An unexpected error occurred during registration.")