"""
This module handles all the database operations for the user model
such as create, read, update, delete, etc.
"""

from sqlalchemy import select, update, delete, and_
from app.config import db, commit_rollback
from app.models import user
from app.models.user import User
from app.models.role import Role
from .base_repository import BaseRepo
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError


class UserRepo(BaseRepo):
    
    model = user.User

    @classmethod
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
    async def get_by_email(cls, email: str) -> User | None:
        """
        Fetches a user by email.

        Args:
            email (str): The email of the user to be fetched.

        Returns:
            User | None: The user with the specified email, or None if not found.
        """
        try:
            query = select(User).where(User.email == email)
            return (await db.execute(query)).scalar_one_or_none()
        except SQLAlchemyError as e:
            print(f"The following error occurred: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
        except Exception as e:
            print(f"The following error occurred: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
    

    @classmethod
    async def get_all_admins(cls) -> list[User]:
        """
        Fetches all admin users from the database.

        Returns:
            list[User]: A list of users with admin permissions.
        """
        # Define the query to get users with admin roles
        query = select(User).join(Role).where(
            Role.permissions['users'].contains(['create', 'read', 'update', 'delete'])
        )

        # Execute the query and fetch the results
        result = await db.execute(query)
        admins = result.scalars().all()
        
        # Return the list of admin users
        return admins
    
    @classmethod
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
