import secrets
import string
from typing import Optional

from app.utils.auth.hashing import hash_password
from fastapi import HTTPException, BackgroundTasks
from sqlalchemy.exc import SQLAlchemyError

from app.helpers.send_email import send_confirmation_email
from app.helpers.logging_config import get_logger
from app.models.user import User
from app.repositories.user_repository import UserRepo
from app.repositories.corporate_repository import CorporateRepo
from app.schemas import BaseUserDataSchema, CorporateUserCreateSchema, TokenDataSchema, UserRole
from app.config import db
from app.utils.auth.user_utils import create_new_user, fetch_role_by_name, validate_email

logger = get_logger(__name__)

def generate_secure_password(length=12) -> str:
    """
    Generate a secure random password.
    Args:
        length (int): Length of the password. Default is 12 characters.
    
    Returns:
        str: A secure randomly generated password.
    """
    alphabet = string.ascii_letters + string.digits + string.punctuation
    password = ''.join(secrets.choice(alphabet) for _ in range(length))
    return password

async def create_corporate_user(
        background_tasks: BackgroundTasks,
        user_data: CorporateUserCreateSchema, 
        current_user: TokenDataSchema
        ):
    """
    Creates a new user under a corporate.

    Args:
        user_data (CorporateUserCreateSchema): The data for the new user being created.
        current_user (TokenDataSchema): Information about the authenticated corporate admin.

    Returns:
        dict: A dictionary containing the newly created user's details.
    """
    try:
        # Validate email format and check if it's disposable
        if not await validate_email(user_data.email):
            logger.error(f"Invalid email detected: {user_data.email}")
            raise HTTPException(status_code=400, detail="Invalid email format")
        
        # Fetch the user details based on the user_id from the current_user token
        user = await UserRepo.get_by_id(current_user.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        # Fetch the corporate details using the corporate_id from the user record
        corporate = await CorporateRepo.get_by_id(user.corporate_id)
        if not corporate:
            logger.error(f"Corporate not found: {user.corporate_id}")
            raise HTTPException(status_code=404, detail="Corporate not found.")
        
        # Determine the role based on the is_corporate_admin flag
        role = await fetch_role_by_name(
            UserRole.CORPORATE_USER.value,
            db
        )

        if not role:
            raise HTTPException(status_code=400, detail="User role not found. Please seed the roles.")
        # Generates a secure password for the new user
        generated_password = generate_secure_password()

        new_user = create_new_user(
                fname=user_data.fname,
                lname=user_data.lname,
                email=user_data.email,
                password=generated_password,
                role_id=role.id,
                corporate_id=corporate.id,
            )
        await UserRepo.create(new_user)
        # Re-fetch the user with the role eagerly loaded
        new_user_with_role = await UserRepo.get_by_id(new_user.id)

        # Schedule the email to be sent in the background
        background_tasks.add_task(send_confirmation_email, new_user_with_role)
        return {
            "id": new_user.id,
            "email": new_user.email,
            "fname": new_user.fname,
            "lname": new_user.lname,
            "corporate_id": new_user.corporate_id,
            "created_at": new_user.created_at,
        }
    except SQLAlchemyError as e:
        logger.error(f"Database error: {e}")
        raise HTTPException(status_code=500, detail="A database error occurred during registration.")
    except HTTPException as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        logger.error(f"An error occurred while creating the corporate user: {e}")
        raise HTTPException(status_code=500, detail="An error occurred while creating the corporate user.") from e


async def set_initial_password_with_reset_code(reset_code: str, new_password: str) -> None:
    """
    Allows a new user to set their initial password using a reset code.
    
    Args:
        reset_code (str): The reset code that was sent to the user's email.
        new_password (str): The new password to be set (will be hashed).
    
    Raises:
        HTTPException: If the reset code is invalid or expired.
    """
    user = await UserRepo.get_by_reset_code(reset_code)
    
    if not user:
        raise HTTPException(status_code=404, detail="Invalid or expired reset code")
    if user.verified:
        raise HTTPException(status_code=400, detail="User has already set their password")
    
    user.verified = True
    # Hash the new password
    hashed_password = hash_password(new_password)

    # Update the new corp user's password and clear the reset code fields
    await UserRepo.update_password(user, hashed_password)
    
    return None

async def list_corporate_users(current_user: TokenDataSchema, verified: Optional[bool] = None) -> dict:
    """
    Fetch corporate users for the current corporate admin, optionally filtering by verification status.

    Args:
        current_user (TokenDataSchema): The authenticated corporate admin.
        verified (Optional[bool]): Whether to filter users by their verification status.

    Returns:
        dict: A dictionary with the list of corporate users.
    """
    corporate_id = current_user.corporate_id
    if not corporate_id:
        raise HTTPException(status_code=400, detail="Corporate ID not found for the current user.")

    # Fetch corporate users using the repository method
    users = await UserRepo.get_corporate_users(corporate_id, verified)
    
    # Serialize users 
    serialized_users = [
        BaseUserDataSchema(
            id=user.id,
            fname=user.fname,
            lname=user.lname,
            email=user.email,
            created_at=user.created_at,
            updated_at=user.updated_at,
            verified=user.verified,
            is_blocked=user.is_blocked,
            role=user.role.role_name if user.role else None,
            corporate_id=user.corporate_id
        ).dict(exclude_none=True)
        for user in users
    ]

    if not serialized_users:
        return {"corporate_users": [], "message": "No corporate users found."}
    
    return {"corporate_users": serialized_users, "message": "Corporate users fetched successfully."}


async def delete_corporate_user(user_id: int, corporate_id: int) -> None:
    """
    Controller to delete a corporate user.
    
    Args:
        user_id (int): The ID of the user to be deleted.
        corporate_id (int): The corporate ID of the current authenticated admin.

    Raises:
        HTTPException: If user not found or unauthorized access is attempted.

    Returns:
        None: User will be deleted.
    """
    # Fetch the user by their ID from the User repository
    user = await UserRepo.get_by_id(user_id)
    
    # Check if the user exists
    if not user:
        logger.error(f"User {user_id} not found for corporate {corporate_id}.")
        raise HTTPException(status_code=404, detail="User not found.")
    # Check if the user belongs to the current corporate
    if user.corporate_id != corporate_id:
        logger.error(f"Unauthorized deletion attempt for user {user_id} by corporate {corporate_id}.")
        raise HTTPException(status_code=403, detail="You do not have permission to delete this user.")
    
    # Proceed to delete the user
    await UserRepo.delete(user_id)

    # Log the successful deletion
    logger.info(f"User {user_id} deleted successfully under corporate {corporate_id}.")
