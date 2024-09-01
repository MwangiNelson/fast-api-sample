import asyncio
import logging
import re
from datetime import datetime, timezone

from decouple import config
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.sql import select
from sqlalchemy.exc import SQLAlchemyError
from typing import Union

from ..config import db, commit_rollback
from ..helpers.send_email import send_confirmation_email, send_notification_emails_to_admins
from ..helpers.email_validator import is_disposable_email
from ..models.user import User
from ..models.role import Role
from ..repositories.auth_repository import JWTRepository
from ..repositories.user_repository import UserRepo
from ..schemas import RegisterUser, RegisterResponseSchema, BaseUserDataSchema, LoginResponseSchema, LoginSchema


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
async def register_regular_user(request: RegisterUser) -> RegisterResponseSchema:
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
    regular_user_role = await db.execute(select(Role).where(Role.role_name == "RegularUser"))
    role = regular_user_role.scalar_one_or_none()

    if not role:
        raise HTTPException(status_code=400, detail="RegularUser role not found. Please seed the roles.")

    # Create a new user with the fetched role_id
    new_user = User(
        fname=request.fname,
        lname=request.lname,
        email=request.email,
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
        asyncio.create_task(send_notification_emails_to_admins(new_user, admins))

        # Use the BaseUserDataSchema to serialize user details
        user_data = BaseUserDataSchema(
            id=new_user.id,
            fname=new_user.fname,
            lname=new_user.lname,
            email=new_user.email,
            created_at=new_user.created_at,
            updated_at=new_user.updated_at,
            verified=new_user.verified,
            role="User",
            corporate_id=new_user.corporate_id
        )

        # Construct the response using RegisterResponseSchema
        return RegisterResponseSchema(
            status="success",
            data={"user": user_data.dict()},
            message="Registration successful. Please await verification of your account."
        )
    
    except SQLAlchemyError as e:
        logger.error(f"Database error: {e}")
        raise Exception("A database error occurred. Please try again later.")

    except Exception as e:
        await commit_rollback()
        raise HTTPException(status_code=500, detail="Registration failed due to an internal error.")


async def login_user(request: LoginSchema) -> LoginResponseSchema:
    """
    Log in a user.
    
    Args:
        request (LoginSchema): A validated user schema from the request body.
        
    Returns:
        LoginResponseSchema: The details of the authenticated user.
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
        
        return LoginResponseSchema(
            token=token,
            user_role=user_role.role_name,
            corporate_id=user.corporate_id
        )
    except HTTPException as e:
        print(f"An HTTPException occurred: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred during login.")
