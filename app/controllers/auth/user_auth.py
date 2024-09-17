import asyncio
import logging
import random
import re
import string
from datetime import datetime, timezone, timedelta

from decouple import config
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.sql import select
from typing import Dict

from ...config import db, commit_rollback
from ...helpers.email_validator import is_disposable_email
from ...helpers.logging_config import get_logger
from ...helpers.send_email import (
    send_confirmation_email,
    send_reset_code_email,
    
)
from ...models.role import Role
from ...models.user import User
from ...models.subscription import Subscription
from ...models.subscription import SubscriptionStatus
from ...repositories.auth_repository import JWTRepository
from ...repositories.user_repository import UserRepo
from ...repositories.subscription_repository import SubscriptionRepo
from ...schemas import (
    BaseUserDataSchema,
    LoginResponseSchema,
    LoginSchema,
    RegisterUser,
    ResetCodeSchema,
    ResetPasswordSchema,
    UserRole,
    EmailVerificationSchema,
     UpdatePasswordSchema
)



logger = get_logger(__name__)

# Config constants
SECRET_KEY = config('SECRET_KEY')
ALGORITHM = config('ALGORITHM', default="HS256")
ACCESS_TOKEN_VALIDITY = int(config('ACCESS_TOKEN_VALIDITY', default=30))

# OAuth2 and password hashing setup
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="auth/login")
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Token and Token Data Schemas
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    id: int | None = None
    email: str | None = None

# Helper function to validate email format
def is_valid_email(email: str) -> bool:
    email_regex = r'^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+$'
    return re.match(email_regex, email) is not None

# Register a regular user
async def register_regular_user(request: RegisterUser) -> BaseUserDataSchema:
    # Validate email format and check if it's disposable
    if not is_valid_email(request.email):
        raise HTTPException(status_code=400, detail="Invalid email format")
    if is_disposable_email(request.email):
        raise HTTPException(status_code=400, detail="Disposable emails are not allowed")

    existing_user = await UserRepo.get_by_email(request.email)
    if existing_user:
        raise HTTPException(status_code=409, detail="Email already exists")

    current_time = datetime.now(timezone.utc)
    # Fetch the RegularUser role from the database
    regular_user_role = await db.execute(select(Role).where(Role.role_name == UserRole.REGULAR_USER.value))
    role = regular_user_role.scalar_one_or_none()

    if not role:
        raise HTTPException(status_code=400, detail="RegularUser role not found. Please seed the roles.")


    expire_date = current_time + timedelta(hours=6)
    reset_code = ''.join(random.choices(string.ascii_letters + string.digits, k=8))

    # Create a new user with the fetched role_id
    new_user = User(
        fname=request.fname,
        lname=request.lname,
        email=request.email,
        reset_code=reset_code,
        reset_code_expires=expire_date,
        password_hash=pwd_context.hash(request.password),
        role_id=role.id,
        verified=False,
        created_at=current_time,
        updated_at=current_time
    )

    try:
        await UserRepo.create(new_user)
        await db.refresh(new_user, ['id', 'fname', 'lname', 'email'])

        # Trigger asynchronous tasks for sending emails
        await send_confirmation_email(new_user)
        # asyncio.create_task(send_notification_emails_to_admins(new_user, admins))    

        # Use the BaseUserDataSchema to serialize user details
        
        user_data = BaseUserDataSchema(
            id=new_user.id,
            fname=new_user.fname,
            lname=new_user.lname,
            email=new_user.email,
            created_at=new_user.created_at,
            updated_at=new_user.updated_at,
            verified=new_user.verified,
            role=UserRole.REGULAR_USER.value,
            corporate_id=new_user.corporate_id
        )

        return user_data
    
    except SQLAlchemyError as e:
        logger.error(f"Database error: {e}")
        raise HTTPException(status_code =e.status_code, detail=e.detail)
    
    except HTTPException as e:
        await commit_rollback()
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)

    except Exception as e:
        await commit_rollback()
        raise HTTPException(status_code=500, detail="Registration failed due to an internal error.")


async def login_user(request: LoginSchema) -> LoginResponseSchema:
    """
    Authenticates a user based on the provided credentials.

    Args:
        request (LoginSchema): The login request containing the user's email and password.

    Returns:
        LoginResponseSchema: Contains the user's authentication token, role, corporate ID, 
        and active subscriptions if the login is successful.
    """
    try:
        user = await UserRepo.get_by_email(request.email)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        if not user.verified:
            raise HTTPException(status_code=401, detail="User account not verified.")

        if not pwd_context.verify(request.password, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid email or password.")

        # token = JWTRepository(data={'email': user.email}).generate_token()
        user_role = await UserRepo.get_role_by_id(user.role_id)
        token = JWTRepository(data={'email': user.email, 'user_id': user.id, 'user_role': user_role.role_name}).generate_token()
        
        # Fetch the user's subscriptions using the UserRepo method
        all_subscriptions = await UserRepo.get_subscriptions(user.id)

        # Filter to get active subscriptions only
        active_subscriptions = [
            {
                "type": sub.subscription_type.name,
                "start_date": sub.start_date.isoformat(),
                "end_date": sub.end_date.isoformat() if sub.end_date else None,
                "status": sub.status.value
            }
            for sub in all_subscriptions if sub.status == SubscriptionStatus.ACTIVE
        ]

        # TODO: Define the most relevant subscription and adjust the logic accordingly.
        subscription_details = active_subscriptions if active_subscriptions else []

        return LoginResponseSchema(
            token=token,
            user_role=user_role.role_name,
            corporate_id=user.corporate_id,
            subscriptions=subscription_details
        )
    except HTTPException as e:
        logger.error(f"HTTP error occurred during login: {e.detail}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        logger.error(f"Unexpected error during login: {e}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred during login.")

async def reset_code(request: ResetCodeSchema) -> dict:
    """
    Reset code route to send a reset code to the user's email.
    This route uses the forgot_password function from the auth controller to handle the reset code process.

    Args:
        request (ResetCodeSchema): A validated user schema from the request body.

    Returns:
        dict: A message indicating the status of the reset code process.
    """
    try:
        user = await UserRepo.get_by_email(request.email)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        if not user.verified:
            raise HTTPException(status_code=401, detail="User account not verified.")
        
        current_time = datetime.now(timezone.utc)
        expire_date = current_time + timedelta(hours=6)
        reset_code = ''.join(random.choices(string.ascii_letters + string.digits, k=6))
        user.reset_code = reset_code
        user.reset_code_expires = expire_date
        await commit_rollback()

        # Send the reset code to the user's email
        await send_reset_code_email(user)
        return {"message": "Reset code sent successfully."}
    except SQLAlchemyError as e:
        logger.error(f"Database error: {e}")
        raise HTTPException(status_code=500, detail=f"The following error occurred: {e}")
    
    except HTTPException as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {e}")
    

async def reset_password(request: ResetPasswordSchema) -> dict:
    """
    Reset password route to reset the user's password.
    This route uses the reset_password function from the auth controller to handle the password reset process.

    Args:

        user (ResetPasswordSchema): A validated user schema from the request body.
                                    with email, reset_code, and new_password fields.

    Returns:
        dict: A message indicating the status of the password reset process.
    """
    try:
        user = await UserRepo.get_by_email(request.email)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        if not user.verified:
            raise HTTPException(status_code=401, detail="User account not verified.")

        if user.reset_code != request.reset_code:
            raise HTTPException(status_code=400, detail="Invalid reset code.")
        
        # Ensure current_time is offset-aware
        current_time = datetime.now(timezone.utc)

        # Convert naive datetime to offset-aware
        if user.reset_code_expires.tzinfo is None:
            user_reset_code_expires = user.reset_code_expires.replace(tzinfo=timezone.utc)
        else:
            user_reset_code_expires = user.reset_code_expires

        if user_reset_code_expires < current_time:
            raise HTTPException(status_code=400, detail="Reset code has expired. Please request a new one.")

        password = pwd_context.hash(request.new_password)
        await UserRepo.update_password(user, password)
        return {"message": "Password reset successful."}
    except SQLAlchemyError as e:
        logger.error(f"Database error: {e}")
        raise HTTPException(status_code=500, detail=f"The following error occurred: {e}")
    except HTTPException as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {e}")
    

async def verify_email(request: EmailVerificationSchema) -> Dict[str, str]:
    """
    Verifies the user's email and assigns a free subscription.
    by default user is assigned a free subscription to start with this is 
    to allow user to use the application and see the value of the application as well spread the word to other users.

    Args:
        request (EmailVerificationSchema): Validated schema containing user_id and reset_code.

    Returns:
        Dict[str, str]: A message indicating the success of the email verification.

    Raises:
        HTTPException: Raised in case of user not found, invalid reset code, code expiration, 
        subscription errors, or unexpected issues.
    """
    try:
        # Fetch the user by email
        print(f"request.email: {request.email}")
        user = await UserRepo.get_by_email(request.email)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        
        _validate_reset_code(user.reset_code, request.reset_code)
        _check_code_expiration(user.reset_code_expires)

        #if use is verified, return message
        if user.verified==True:
            raise HTTPException(status_code=400, detail="User already verified.")
        verify = await UserRepo.verify_user(user)
        if not verify:
            raise HTTPException(status_code=500, detail="Email verification failed. Please try again.")
        
        # Assign a free subscription to the user
        verify = await SubscriptionRepo.assign_free_subscription(user.id)
        if not verify:
            raise HTTPException(status_code=500, detail="Free subscription assignment failed.")

        return {"message": "Email verified successfully."}

    except HTTPException as e:
        logger.error(f"HTTP error: {e.detail}")
        raise
    except SQLAlchemyError as e:
        logger.error(f"Database error: {e}")
        raise HTTPException(status_code=500, detail="A database error occurred.")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred.")



def _validate_reset_code(stored_code: str, provided_code: str) -> None:
    """Validate that the provided reset code matches the stored reset code."""
    if stored_code != provided_code:
        raise HTTPException(status_code=400, detail="Invalid verification code.")


def _check_code_expiration(reset_code_expires: datetime) -> None:
    """Check if the reset code has expired based on the current time."""
    current_time = datetime.now(timezone.utc)
    expiration_time = reset_code_expires.replace(tzinfo=timezone.utc)

    logger.info(f"Current time: {current_time}, Expiration time: {expiration_time}")

    if expiration_time < current_time:
        raise HTTPException(status_code=400, detail="Verification code has expired. Please request a new one.")
        return

async def update_password(request: UpdatePasswordSchema) -> dict:
    """
    Update the user's password with the old password. This route is authenticated.

    Args:
        request (UpdatePasswordSchema): A validated user schema from the request body.

    Returns:
        dict: A message indicating the status of the password update process.
    """
    try:
        user = await UserRepo.get_by_id(request.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")
        
        if not pwd_context.verify(request.old_password, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid old password.")

        password = pwd_context.hash(request.new_password)
        await UserRepo.update_password(user, password)
        
        return {"message": "Password updated successfully."}
    except SQLAlchemyError as e:
        logger.error(f"Database error: {e}")
        raise HTTPException(status_code=500, detail=f"The following error occurred: {e}")
    except HTTPException as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {e}")