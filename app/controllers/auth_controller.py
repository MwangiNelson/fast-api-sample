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

from ..config import db, commit_rollback
from ..helpers.email_validator import is_disposable_email
from ..helpers.send_email import (
    send_confirmation_email,
    send_notification_emails_to_admins,
    send_reset_code_email,
)
from ..models.role import Role
from ..models.user import User
from ..models.subscription import SubscriptionStatus
from ..repositories.auth_repository import JWTRepository
from ..repositories.user_repository import UserRepo
from ..schemas import (
    BaseUserDataSchema,
    LoginResponseSchema,
    LoginSchema,
    RegisterUser,
    ResetCodeSchema,
    ResetPasswordSchema,
    UserRole,
    EmailVerificationSchema
)



logger = logging.getLogger(__name__)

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

        # Fetch admins to pass to the email function
        admins = await UserRepo.get_all_admins()

        # Trigger asynchronous tasks for sending emails
        await send_confirmation_email(new_user)
        # asyncio.create_task(send_notification_emails_to_admins(new_user, admins))    

        # Test fail here because of expired user object
        logger.warning(f" Serializing User {new_user.email} for response, where code fails because of exired user object")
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

        token = JWTRepository(data={'email': user.email}).generate_token()
        user_role = await UserRepo.get_role_by_id(user.role_id)
        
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

        #TODO: Return only the most relevant subscription.
        #TODO: we need to define what the most relevant subscription would be.
        # currently returning all active subscriptions
        subscription_details = active_subscriptions if active_subscriptions else None
        return LoginResponseSchema(
            token=token,
            user_role=user_role.role_name,
            corporate_id=user.corporate_id,
            subscriptions=subscription_details
        )
    except HTTPException as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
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
    

async def verify_email(request: EmailVerificationSchema) -> dict:
    """
    Verify email route to verify the user's email.
    This route uses the verify_email function from the auth controller to handle the email verification process.

    Args:

        user (EmailVerificationSchema): A validated user schema from the request body with email and verification_code.

    Returns:
        dict: A message indicating the status of the email verification process.
    """
    try:
        user = await UserRepo.get_by_id(request.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        if user.reset_code != request.reset_code:
            raise HTTPException(status_code=400, detail="Invalid verification code.")

        # Ensure current_time is offset-aware
        current_time = datetime.now(timezone.utc)

        # Convert naive datetime to offset-aware
        if user.reset_code_expires.tzinfo is None:
            user_reset_code_expires = user.reset_code_expires.replace(tzinfo=timezone.utc)
        else:
            user_reset_code_expires = user.reset_code_expires

        if user_reset_code_expires < current_time:
            raise HTTPException(status_code=400, detail="Verification code has expired. Please request a new one.")

        await UserRepo.verify_user(user)
        return {"message": "Email verified successful."}
    except SQLAlchemyError as e:
        logger.error(f"Database error: {e}")
        raise HTTPException(status_code=500, detail=f"The following error occurred: {e}")
    except HTTPException as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {e}")