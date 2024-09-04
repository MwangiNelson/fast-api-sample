from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Response, Body
import logging


from ..helpers.responses import registration_responses, login_responses, reset_password_responses, forgot_password_responses
from ..controllers.auth_controller import register_regular_user, login_user
from ..helpers import ApiResponse
from ..helpers import responses as ApimodelResponses
from ..schemas import RegisterUser, RegisterResponseSchema, LoginResponseSchema, LoginSchema, ResponseSchema, ResetCodeSchema, ResetPasswordSchema
from ..controllers import auth_controller

logger = logging.getLogger(__name__)


router = APIRouter(prefix='/auth', tags=['auth'])

@router.post(
    '/register',
    response_model=ResponseSchema,
    responses=registration_responses,
    status_code=status.HTTP_201_CREATED
)
async def register(user: Annotated[RegisterUser, Body(...)], response: Response):
    """
    Register route to create a new regular user.
    This route uses the register_regular_user function from the auth controller to handle user registration.
    
    Args:
        user: RegisterUser - A validated user schema from the request body.

    Returns:
        ResponseSchema: The message and status and data of the registered user or an error message.
    """
    try:
        data = await register_regular_user(user)
        data = data.dict()
        return ApiResponse.create_response(
            data=data, 
            message="User registration successful", 
            status="success"
        )
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(
            message=e.detail, 
            status="error",
            data=None
        )
    except Exception as e:
        response.status_code = 500
        return ApiResponse.create_response(
            message="An unexpected error occurred during registration.", 
            status="error",
            data=None
        )

@router.post('/login',
                response_model=ResponseSchema,
                responses=login_responses)
async def login(user: Annotated[LoginSchema, Body(...)], response: Response):
    """
    Login route to authenticate a user.
    This route uses the login_user function from the auth controller to handle user login.

    Args:
        user: LoginSchema - A validated user schema from the request body.
        response: Response - The response object to set the status code dynamically.

    Returns:
        ResponseSchema: The details of the authenticated user or an error message.
    """
    try:
        data = await login_user(user)
        #update data to a dictionary
        data = data.dict()
        return ApiResponse.create_response(data=data, message="Login successful", status="success")
    except HTTPException as e:
        response.status_code = e.status_code  # Correct way to set the status code
        print(f"An HTTPException occurred on router level: {e}")
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        response.status_code = 500  # Correct way to set the status code
        print(f"An unexpected error occurred on router level: {e}")
        return ApiResponse.create_response(message="An unexpected error occurred during login.", status="error", data=None)


@router.get('/reset-code',
                response_model=ResponseSchema,
                responses=forgot_password_responses)
async def reset_code(User: Annotated[ResetCodeSchema, Depends()], response: Response):
    """
    Reset code route to send a reset code to the user's email.
    This route uses the forgot_password function from the auth controller to handle the reset code process.

    Args:
        user: ResetCodeSchema - A validated user schema from the request body.
        response: Response - The response object to set the status code dynamically.

    Returns:
        ResponseSchema: The message indicating the status of the reset code process.
    """
    try:
        data = await auth_controller.reset_code(User)
        
        return ApiResponse.create_response(data=data, message="Reset code sent successfully", status="success")
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        response.status_code = 500
        return ApiResponse.create_response(message="An unexpected error occurred during reset code generation.", status="error", data=None)


@router.post('/reset-password',
                response_model=ResponseSchema,
                responses=reset_password_responses)
async def reset_password(User: Annotated[ResetPasswordSchema, Depends()], response: Response):
    """
    Reset password route to reset the user's password.
    This route uses the reset_password function from the auth controller to handle the password reset process.

    Args:

        user: ResetPasswordSchema - A validated user schema from the request body with email, reset code, and new password.

        response: Response - The response object to set the status code dynamically.

    Returns:
    
        ResponseSchema: The schema containing the status, message, and data of the password reset process.
    """
    try:
        data = await auth_controller.reset_password(User)
        
        return ApiResponse.create_response(data=data, message="Password reset successful", status="success")
    except HTTPException as e:
        logger.error(f"An HTTPException occurred: {e}")
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        response.status_code = 500
        return ApiResponse.create_response(message="An unexpected error occurred during password reset.", status="error", data=None)