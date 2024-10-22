"""
This module handles all the database operations for the user model
such as create, read, update, delete, etc.
"""

from datetime import datetime
from typing import Optional
from sqlalchemy import select
from datetime import datetime, timedelta
from app.config import db, commit_rollback
from app.helpers.logging_config import get_logger
from app.models.user import User
from app.models.role import Role
from app.models.subscription import Subscription
from app.models.corporate import Corporate
from app.utils.auth.hashing import hash_password
from .base_repository import BaseRepo
from app.utils.error_handlers import db_error_handler
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from ..schemas import AllUsersResponseSchema

logger = get_logger(__name__)

class UserRepo(BaseRepo):
    
    model = User

    @classmethod
    @db_error_handler
    async def create(cls, user: User) -> User:
        """
        Creates a new user record in the database.

        Args:
            user (User): The user object to be created.

        Returns:
            User: The created user with refreshed fields (e.g., id, name, email).
        """
        # Add the user to the session
        db.add(user)
        
        # Commit and refresh user to get updated fields
        await commit_rollback()
        await db.refresh(user, ['id', 'fname', 'lname', 'email'])
        return user
    
    @classmethod
    @db_error_handler
    async def get_by_email(cls, email: str) -> User | None:
        """
        Fetches a user by email.

        Args:
            email (str): The email of the user to be fetched.

        Returns:
            User | None: The user with the specified email, or None if not found.
        """
        query = select(User).options(selectinload(User.role)).where(User.email == email)
        result = await db.execute(query)
        user = result.scalar_one_or_none()
        return user
    
    @classmethod
    @db_error_handler
    async def get_by_id(cls, user_id: int) -> User | None:
        """
        Fetches a user by ID.

        Args:
            user_id (int): The ID of the user to be fetched.

        Returns:
            User | None: The user with the specified ID, or None if not found.
        """
        query = select(User).options(selectinload(User.role)).where(User.id == user_id)
        return (await db.execute(query)).scalar_one_or_none()
        

    @classmethod
    @db_error_handler
    async def get_all_admins(cls) -> list[User]:
        """
        Fetches all admin users from the database.

        Returns:
            list[User]: A list of admin users with permissions to manage users.
        """
        query = select(User).join(Role).where(
            Role.permissions['users'].contains(['create', 'read', 'update', 'delete'])
        )
        result = await db.execute(query)
        admins = result.scalars().all()
        return admins
    
    @classmethod
    @db_error_handler
    async def get_role_by_id(cls, role_id: int) -> Role | None:
        """
        Fetches a role by its ID.

        Args:
            role_id (int): The ID of the role to be fetched.

        Returns:
            Role | None: The role with the specified ID, or None if not found.
        """
        query = select(Role).where(Role.id == role_id)
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    @classmethod
    @db_error_handler
    async def update_password(cls, user: User, password: str) -> User:
        """
        Updates the password of a user.
        set reset_code = None, reset_code_expires = None

        Args:
            user (User): The user whose password is to be updated.
            password (str): The new password to be set.

        Returns:
            User: The user with the updated password.
        """
        user.password_hash = password
        user.reset_code = None
        user.reset_code_expires = None
        await commit_rollback()
        return user

    @classmethod
    async def verify_user(cls, user: User) -> User:
        """
        Verifies a user by setting the is_verified field to True.

        Args:
            user (User): The user to be verified.

        Returns:
            User: The verified user.
        """
        try:
            user.verified = True
            user.reset_code = None
            user.reset_code_expires = None
            await commit_rollback()
            return user
        except SQLAlchemyError as e:
            raise HTTPException(status_code=500, detail="An unexpected sqlalchemy error occurred.")
        except Exception as e:
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
        
    @classmethod
    @db_error_handler
    async def get_subscriptions(cls, user_id: int) -> list[Subscription]:
        """
        Fetch all subscriptions associated with a user by user_id, 
        eagerly loading the subscription_type relationship.

        Args:
            user_id (int): The ID of the user.

        Returns:
            list[Subscription]: A list of subscriptions associated with the user.
        """
        # Execute the query to fetch subscriptions
        subscriptions_query = await db.execute(
            select(Subscription)
            .options(selectinload(Subscription.subscription_type))  # Eager loads the subscription_type relationship
            .where(Subscription.user_id == user_id)
        )
        
        # Fetch all subscriptions from the query result
        subscriptions = subscriptions_query.scalars().all()

        return subscriptions
    
    @classmethod
    @db_error_handler
    async def get_user_permissions_by_role(cls, role_name: str) -> dict:
        """
        Fetches permissions associated with a role.

        Args:
            role_name (str): The name of the role.

        Returns:
            dict: The permissions associated with the role.
        """
        try:
            query = select(Role).where(Role.role_name == role_name)
            result = await db.execute(query)
            role = result.scalar_one_or_none()

            if role:
                return role.permissions
            else:
                raise HTTPException(status_code=404, detail="Role not found.")
        except SQLAlchemyError as e:
            raise HTTPException(status_code=500, detail="An unexpected error occurred while fetching permissions.")
    
    @classmethod
    @db_error_handler
    async def get_by_reset_code(cls, reset_code: str) -> User:
        """
        Fetch a user by their reset code.

        Args:
            reset_code (str): The reset code sent to the user.

        Returns:
            User: The user corresponding to the reset code, or None if not found.
        """
        query = select(User).where(User.reset_code == reset_code, User.reset_code_expires > datetime.utcnow())
        result = await db.session.execute(query)
        return result.scalar_one_or_none()

    @classmethod
    @db_error_handler
    async def update_reset_code(cls, user: User, reset_code: str) -> User:
        """
        Updates the reset code of a user. also sets reset_code_expires to 1 hour from now.

        Args:
            user (User): The user whose reset code is to be updated.
            reset_code (str): The new reset code to be set.

        Returns:
            User: The user with the updated reset code.
        """
        user.reset_code = reset_code
        user.reset_code_expires = datetime.now() + timedelta(hours=1)
        await commit_rollback()
        return user
    
    @classmethod
    @db_error_handler
    async def get_corporate_users(cls, corporate_id: int, verified: Optional[bool] = None) -> list[User]:
        """
        Fetches users belonging to a corporate, optionally filtered by verification status.

        Args:
            corporate_id (int): The ID of the corporate to filter users.
            verified (Optional[bool]): Whether to filter by verified status.

        Returns:
            list[User]: A list of users matching the criteria.
        """
        query = select(User).where(User.corporate_id == corporate_id).options(selectinload(User.role))
        
        if verified is not None:
            query = query.where(User.verified == verified)
        
        result = await db.execute(query)
        return result.scalars().all()
    
    @classmethod
    @db_error_handler
    async def block_user(cls, user_id: int) -> User:
        """
        Blocks the user by setting the is_blocked field to True.

        Args:
            user_id (int): The ID of the user to block.

        Returns:
            User: The updated user with is_blocked set to True.
        """
        # Check if the user exists
        user = await cls.get_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")
        await cls.update(user_id, is_blocked=True)

        logger.info(f"User with ID {user_id} and has been blocked.")
        return await cls.get_by_id(user_id)

    @classmethod
    @db_error_handler
    async def unblock_user(cls, user_id: int) -> User:
        """
        Unblocks the user by setting the is_blocked field to False.

        Args:
            user_id (int): The ID of the user to unblock.

        Returns:
            User: The updated user with is_blocked set to False.
        """
        # Check if the user exists
        user = await cls.get_by_id(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")
        await cls.update(user_id, is_blocked=False)
        logger.info(f"User with ID {user_id} has been unblocked.")
        return await cls.get_by_id(user_id)