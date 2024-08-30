"""
This module handles all the database operations for the user model
such as create, read, update, delete, etc.
"""

from sqlalchemy import select
from app.config import db, commit_rollback
from app.models.user import User
from app.models.role import Role
from .base_repository import BaseRepo
from app.utils.error_handlers import db_error_handler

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
        query = select(cls.model).where(cls.model.email == email)
        result = await db.execute(query)
        return result.scalar_one_or_none()
    

    @classmethod
    @db_error_handler
    async def get_all_admins(cls) -> list[User]:
        """
        Fetches all admin users from the database using a separate session.
    
        This method is primarily used to send notification emails to all admin users when 
        a new user registers. It is often called within an asynchronous task 
        (using `asyncio.create_task`), which runs independently from the main transaction 
        flow of the application.
    
        Using a new session ensures that database operations within this method do not 
        interfere with the main session, preventing session state conflicts, especially 
        since the method operates in a different asynchronous context. This isolation 
        keeps the database interactions safe and predictable when running in a separate 
        thread or task.
    
        Returns:
            list[User]: A list of admin users with permissions to manage users.
        """
        # Use a new independent session without affecting the main session
        async with await db.new_session() as session:
            query = select(User).join(Role).where(
                Role.permissions['users'].contains(['create', 'read', 'update', 'delete'])
            )
            result = await session.execute(query)
            admins = result.scalars().all()
            return admins
