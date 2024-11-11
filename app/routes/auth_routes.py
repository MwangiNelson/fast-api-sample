from typing import Annotated, Optional

from app.controllers.corporate.corporate_user_controller import set_initial_password_with_reset_code
from fastapi import APIRouter, Depends, HTTPException, status, Response, Body

from app.config import db
from app.repositories.user_repository import UserRepo
from ..controllers.auth import user_auth
from ..controllers.auth.user_auth import register_user, login_user
from ..helpers import ApiResponse
from ..helpers.logging_config import get_logger
from ..helpers.responses.auth_responses import (
    registration_responses,login_responses,reset_password_responses,
    forgot_password_responses,update_password_responses
)
from ..repositories.auth_repository import JWTBearer
from ..schemas import (
    CorporateResetPasswordSchema, RegisterUser,LoginSchema, ResponseSchema, ResetCodeSchema, ResetPasswordSchema,
    EmailVerificationSchema,  UpdatePasswordSchema
)


logger = get_logger(__name__)


router = APIRouter(prefix='/auth', tags=['auth'])

@router.post(
    '/register',
    response_model=ResponseSchema,
    responses=registration_responses,
    status_code=status.HTTP_201_CREATED,
    summary="Register a new user or Corporate admin",
    description="Register a new regular user or a corporate admin. \n"
                "\n Corporate admins will have the ability to complete their company registration by uploading KYC documents post-login."
)
async def register(
    response: Response,
    request: RegisterUser = Body(...),
    is_corporate_admin: Optional[bool] = False
):
    """
    Register a new user or corporate admin.

    This endpoint handles the registration of both regular users and corporate admins using the same process.
    Depending on the `is_corporate_admin` flag, the registration flow adjusts to cater to the specific needs 
    of each user type.

    **User Onboarding Processes:**
    
    1. **Regular User Registration**:
       - A regular user registers with their personal details including `fname`, `lname`, `email`, and `password`.
       - No additional company information is required.
       - The user is assigned a `RegularUser` role.
       - After registration, the user will receive an email for verification.
       - No corporate association is created, and the user can start using the platform after verifying their email, using the default subscription.

    2. **Corporate Admin Registration**:
       - When `is_corporate_admin` is set to `True`, the registration process adjusts to include additional 
         corporate information.
       - The admin provides their personal details (`fname`, `lname`, `email`, and `password`) along with 
         mandatory company details (`company_name`, `company_address`, and optionally `industry`).
       - The admin is assigned a `CorporateAdmin` role.
       - A new corporate entity is created with the provided details, and the user is associated with this corporate.
       - The corporate admin will need to complete KYC (Know Your Customer) requirements post-registration 
         before the company is fully verified.
       - The admin receives a verification email to activate their account.

    **Parameters:**
    
    - `request` (RegisterUser): Contains user details for registration. This includes:
        - `fname` (str): First name of the user.
        - `lname` (str): Last name of the user.
        - `email` (str): Email address of the user.
        - `password` (str): Password for the user's account.
        - `company_name` (Optional[str]): Name of the company if registering as a corporate admin.
        - `company_address` (Optional[str]): Address of the company if registering as a corporate admin.
        - `industry` (Optional[str]): Industry of the company if registering as a corporate admin.
    
    - `is_corporate_admin` (Optional[bool]): A flag to indicate if the registration is for a corporate admin. 
      Default is `False`. If set to `True`, company-related fields must be provided.

    **Returns:**
    
    - On success, returns a JSON response with the registered user data and a message indicating successful 
      registration. The response structure includes user details, role, and associated corporate data 
      (if applicable).

    **Raises:**
    
    - `HTTPException`: Raised for invalid inputs, such as missing company details for corporate admin registration, 
      invalid email format, or if the role cannot be found.
    - `Exception`: Handles unexpected errors during the registration process, including database-related issues.
    """
    try:
        # Calls the unified registration service function
        user_data = await register_user(request, is_corporate_admin=is_corporate_admin)
        data = user_data.model_dump()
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
        logger.error(f"An unexpected error occurred: {e}")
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
        data = data.model_dump(exclude_none=True)
        return ApiResponse.create_response(data=data, message="Login successful", status="success")
    except HTTPException as e:
        response.status_code = e.status_code
        logger.error(f"An HTTPException occurred: {e}")
        if e.status_code == 401 and isinstance(e.detail, dict):
            return ApiResponse.create_response(
                data={"type": e.detail["role_type"]},
                message=e.detail["message"],
                status="error"
            )
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        response.status_code = 500  # Correct way to set the status code
        logger.error(f"An unexpected error occurred: {e}")
        return ApiResponse.create_response(message="An unexpected error occurred during login.", status="error", data=None)


@router.post('/refresh-token', response_model=ResponseSchema)
async def refresh_token(refresh_token: str, response: Response):
    """
    Refreshes the user's JWT token using the provided refresh token.

    Args:
        refresh_token (str): The refresh token to generate a new JWT token.
        response (Response): FastAPI response object for managing status codes.

    Returns:
        ResponseSchema: A response with a new JWT token and refresh token.
    """
    try:
        data = await user_auth.refresh_token(refresh_token)
        return ApiResponse.create_response(data=data, message="Token refreshed successfully", status="success")
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        response.status_code = 500
        return ApiResponse.create_response(message="An unexpected error occurred during token refresh.", status="error", data=None)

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


@router.put('/update-password', response_model=ResponseSchema, responses= update_password_responses, dependencies=[Depends(JWTBearer())])
async def update_password(user: UpdatePasswordSchema, response: Response):
    """
    Update password route to update the user's password.
    This route uses the update_password function from the auth controller to handle the password update process.

    Args:

        user: UpdatePasswordSchema - A validated user schema from the request body with old password and new password.

        response: Response - The response object to set the status code dynamically.

    Returns:
    
        ResponseSchema: The schema containing the status, message, and data of the password update process.
    """
    try:
        data = await user_auth.update_password(user)
        
        return ApiResponse.create_response(data=None, message="Password updated successfully", status="success")
    except HTTPException as e:
        logger.error(f"An HTTPException occurred: {e}")
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        response.status_code = 500
        return ApiResponse.create_response(message="An unexpected error occurred during password update.", status="error", data=None)

@router.put('/set-initial-password', response_model=ResponseSchema, responses=update_password_responses)
async def reset_corporate_password(data: CorporateResetPasswordSchema, response: Response):
    """
    Set the initial password for corporate users using a reset code.

    This endpoint allows new corporate users to set their initial password by providing a
    reset code (sent via email) and the new password. Upon success, the reset code is
    invalidated and the user's can update their account with a new password.

    Args:
        data (CorporateResetPasswordSchema): Includes the reset code and new password.
        response (Response): FastAPI response object for managing status codes.

    Returns:
        ResponseSchema: A response with success or error status.

    Raises:
        HTTPException: Raised if the reset code is invalid, expired
    """
    try:
        await set_initial_password_with_reset_code(data.reset_code, data.new_password)

        return ApiResponse.create_response(
            message="Password updated successfully", 
            status="success", 
            data=None
        )
    except HTTPException as e:
        logger.error(f"HTTPException occurred: {e}")
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        response.status_code = 500
        return ApiResponse.create_response(
            message="An unexpected error occurred during password reset.", 
            status="error", 
            data=None
        )

@router.post('/resend-email',
                response_model=ResponseSchema,
                responses=reset_password_responses)
async def resend_email_verification(Email: str, response: Response):
    """
    Resend email verification route to resend the email verification code to registerd user.
    This route uses the resend_email_verification function from the auth controller to handle the email verification resend process.

    Args:

        Email: str - The email address of the user to resend the email verification code.

        response: Response - The response object to set the status code dynamically.

    Returns:
    
        ResponseSchema: The schema containing the status, message, and data of the email verification resend process.
    """
    try:
        data = await user_auth.resend_email_verification(Email)

        
        return ApiResponse.create_response(data=None, message="Email verification code resent successfully", status="success")
    except HTTPException as e:
        logger.error(f"An HTTPException occurred: {e}")
        response.status_code = e.status_code
        return ApiResponse.create_response(message=e.detail, status="error", data=None)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        response.status_code = 500
        return ApiResponse.create_response(message="An unexpected error occurred during email verification resend.", status="error", data=None)
