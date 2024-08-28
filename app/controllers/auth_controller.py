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

from ..config import db, commit_rollback
from ..helpers.send_email import send_confirmation_email, send_notification_emails_to_admins
from ..models import user
from ..models.role import Role
from ..repositories.auth_repository import JWTRepository
from ..repositories.user_repository import UserRepo
from ..schemas import RegisterRegularUser, RegisterResponseSchema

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
async def register_regular_user(request: RegisterRegularUser) -> RegisterResponseSchema:
    if not is_valid_email(request.email):
        raise HTTPException(status_code=400, detail="Invalid email format")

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
    new_user = user.User(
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

        email_status = await send_confirmation_email(new_user)
        if not email_status:
            await commit_rollback()
            raise HTTPException(status_code=400, detail="Failed to send confirmation email.")

        asyncio.create_task(send_notification_emails_to_admins(new_user))

        return RegisterResponseSchema(
        id=new_user.id,
        fname=new_user.fname,
        lname=new_user.lname,
        email=new_user.email,
        created_at=new_user.created_at,
        updated_at=new_user.updated_at,
        verified=new_user.verified,
        role="RegularUser",
        corporate_id=new_user.corporate_id
    )

    except Exception as e:
        print(e)
        await commit_rollback()
        raise HTTPException(status_code=500, detail="Registration failed due to an internal error.")
