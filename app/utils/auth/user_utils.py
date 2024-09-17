import re
import random
import string
from datetime import datetime, timedelta, timezone
from email_validator import validate_email as validate, EmailNotValidError
from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.role import Role
from app.models.user import User
from app.utils.auth.hashing import hash_password
from app.repositories.user_repository import UserRepo
from app.helpers.logging_config import get_logger
from app.helpers.email_validator import is_disposable_email
from app.utils.error_handlers import db_error_handler

# Initialize logger
logger = get_logger(__name__)


def is_valid_email(email: str) -> bool:
    try:
        validate(email)
        return True
    except EmailNotValidError as e:
        logger.error(f"Email validation error: {str(e)}") 
        return False

# Helper function to generate a reset code and expiration date
def generate_reset_code_and_expiry(hours: int = 6):
    try:
        expire_date = datetime.now(timezone.utc) + timedelta(hours=hours)
        reset_code = ''.join(random.choices(string.ascii_letters + string.digits, k=8))
        return reset_code, expire_date
    except Exception as e:
        logger.error(f"Error generating reset code: {e}")
        raise HTTPException(status_code=500, detail="Error generating reset code")


# Fetch role by name with error handling decorator
@db_error_handler
async def fetch_role_by_name(role_name: str, session: AsyncSession) -> Role:
    """
    Fetches a role by its name from the database.

    Args:
        role_name (str): The name of the role to fetch.
        session (AsyncSession): The SQLAlchemy session object.

    Returns:
        Role: The role object if found.

    Raises:
        HTTPException: If the role is not found or if a database error occurs.
    """
    query = select(Role).where(Role.role_name == role_name)
    result = await session.execute(query)
    role = result.scalar_one_or_none()
    if not role:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Role '{role_name}' not found. Please seed the roles."
        )
    return role


# Common function to validate email and check if it exists
@db_error_handler
async def validate_email(email: str) -> bool:
    """
    Validates the email format and checks if it exists in the database.

    Args:
        email (str): The email to validate.

    Returns:
        bool: True if the email is valid, otherwise it raises an HTTPException.

    Raises:
        HTTPException: If the email is invalid, disposable, or already exists.
    """
    # Check if the email format is valid
    if not is_valid_email(email):
        logger.error(f"Invalid email format detected: {email}")
        raise HTTPException(status_code=400, detail="Invalid email format")

    # Check if the email is disposable
    if await is_disposable_email(email):
        logger.error(f"Disposable email detected: {email}")
        raise HTTPException(status_code=400, detail="Disposable emails are not allowed")

    # Check if the email already exists in the database
    existing_user = await UserRepo.get_by_email(email)
    if existing_user:
        raise HTTPException(status_code=409, detail="Email already exists")

    # Explicitly return True if all checks pass
    return True


# Common function to create a new user
def create_new_user(fname: str, lname: str, email: str, password: str, role_id: int, corporate_id: int = None):
    """
    Creates a new User instance with the provided details.

    Args:
        fname (str): First name of the user.
        lname (str): Last name of the user.
        email (str): Email of the user.
        password (str): Password of the user.
        role_id (int): ID of the role assigned to the user.
        corporate_id (int, optional): ID of the corporate the user belongs to.

    Returns:
        User: The created User object.

    Raises:
        HTTPException: If an error occurs during user creation.
    """
    try:
        reset_code, expire_date = generate_reset_code_and_expiry()
        return User(
            fname=fname,
            lname=lname,
            email=email,
            password_hash=hash_password(password),
            reset_code=reset_code,
            reset_code_expires=expire_date,
            role_id=role_id,
            corporate_id=corporate_id,
            verified=False,
            created_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )
    except Exception as e:
        logger.error(f"Error creating new user: {e}")
        raise HTTPException(status_code=500, detail="Error creating new user")
