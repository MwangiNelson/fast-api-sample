from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status, Response, Body

from sqlalchemy.exc import SQLAlchemyError, StatementError

from app.config import db
from ..controllers.auth import user_auth
from ..controllers.auth.user_auth import register_regular_user, login_user
from ..controllers.auth.corporate_auth import register_corporate_admin
from ..helpers import ApiResponse
from ..helpers.logging_config import get_logger
from ..helpers.auth_responses import (
    registration_responses,login_responses,reset_password_responses,
    forgot_password_responses, corporate_registration_responses
)
from ..schemas import (
    RegisterUser,LoginSchema, ResponseSchema, ResetCodeSchema, ResetPasswordSchema,
    EmailVerificationSchema, RegisterCorporateAdmin
)


logger = get_logger(__name__)


router = APIRouter(prefix='/auth', tags=['auth'])

@router.post(
    '/register-corporate',
    response_model=ResponseSchema,
    responses=corporate_registration_responses,
    status_code=status.HTTP_201_CREATED
)
async def register_corporate(
    admin_data: Annotated[RegisterCorporateAdmin, Body(...)], 
    # kyc_files: list[UploadFile] = File(...), 
    response: Response
):
    """
    Register a corporate admin and their company.

    Args:
        admin_data: RegisterCorporateAdmin - Data required to register the corporate admin.
        kyc_files: list[UploadFile] - List of KYC documents uploaded during registration.

    Returns:
        ResponseSchema: The message, status, and data of the registered corporate admin or an error message.
    """
    try:
        # data = await register_corporate_admin(admin_data, kyc_files)
        data = await register_corporate_admin(admin_data)
        data = data.model_dump()
        return ApiResponse.create_response(
            data=data, 
            message="Corporate registration completed successfully", 
            status="success"
        )
    except HTTPException as e:
        response.status_code = e.status_code
        logger.error(f"An HTTPException occurred: {e}")
        return ApiResponse.create_response(
            message=e.detail, 
            status="error",
            data=e.detail
        )
    except StatementError as e:
        response.status_code = status.HTTP_400_BAD_REQUEST
        logger.error(f"A database statement error occurred: {e}")
        return ApiResponse.create_response(
            message="A database error occurred. Please check your input and try again.", 
            status="error",
            data=None
        )
    except SQLAlchemyError as e:
        response.status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
        logger.error(f"A SQLAlchemy error occurred: {e}")
        return ApiResponse.create_response(
            message="A database error occurred. Please try again.", 
            status="error",
            data=None
        )
    except Exception as e:
        response.status_code = 500
        logger.error(f"An unexpected error occurred: {e}")
        return ApiResponse.create_response(
            message="An unexpected error occurred during corporate registration.", 
            status="error",
            data=None
        )

@router.post(
    '/register',
    response_model=ResponseSchema,
    responses=registration_responses,
    status_code=status.HTTP_201_CREATED
)
async def register(user: Annotated[RegisterUser, Body(...)], response: Response):
    """
-    Register route to create a new regular user.

-    This route handles user registration.
    
    Args:
        user: RegisterUser - A validated user schema from the request body.

    Returns:
        ResponseSchema: The message, status and data of the registered user or an error message.
    """
    try:
        data = await register_regular_user(user)
        data = data.model_dump()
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
-    Authenticates a user using the provided credentials.

    Args:
        user (LoginSchema): A validated user schema from the request body.
        response (Response): The response object used to dynamically set the status code.

    Returns:
        ResponseSchema: Includes the status, message, and relevant data (e.g., user token, role, subscriptions).
    """
    try:
        data = await login_user(user)
        #update data to a dictionary
        data = data.model_dump()
        return ApiResponse.create_response(data=data, message="Login successful", status="success")
    except HTTPException as e:
        response.status_code = e.status_code
        logger.error(f"An HTTPException occurred: {e}")
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        response.status_code = 500  # Correct way to set the status code
        logger.error(f"An unexpected error occurred: {e}")
        return ApiResponse.create_response(message="An unexpected error occurred during login.", status="error", data=None)


@router.post('/reset-code',
                response_model=ResponseSchema,
                responses=forgot_password_responses)
async def reset_code(User: Annotated[ResetCodeSchema, Body(...)], response: Response):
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
        data = await user_auth.reset_code(User)
        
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
        data = await user_auth.reset_password(User)
        
        return ApiResponse.create_response(data=data, message="Password reset successful", status="success")
    except HTTPException as e:
        logger.error(f"An HTTPException occurred: {e}")
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        response.status_code = 500
        return ApiResponse.create_response(message="An unexpected error occurred during password reset.", status="error", data=None)


@router.post('/verify-email',
                response_model=ResponseSchema,
                responses=reset_password_responses)
async def verify_email(User: EmailVerificationSchema, response: Response):
    """
    Verify email route to verify the user's email.
    This route uses the verify_email function from the auth controller to handle the email verification process.

    Args:

        user: ResetPasswordSchema - A validated user schema from the request body with email, reset code, and new password.

        response: Response - The response object to set the status code dynamically.

    Returns:
    
        ResponseSchema: The schema containing the status, message, and data of the email verification process.
    """
    try:
        data = await user_auth.verify_email(User)
        
        return ApiResponse.create_response(data=None, message="Email verified successfully", status="success")
    except HTTPException as e:
        logger.error(f"An HTTPException occurred: {e}")
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        response.status_code = 500
        return ApiResponse.create_response(message="An unexpected error occurred during email verification.", status="error", data=None)