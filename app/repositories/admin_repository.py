"""
This module handles all the admin database operations for the user model 
such as create, read, update, delete, etc.
"""

from sqlalchemy import select
from app.config import db, commit_rollback
from app.models.user import User
from app.models.role import Role
from app.models.subscription import Subscription
from app.models.corporate import Corporate
from .base_repository import BaseRepo
from app.utils.error_handlers import db_error_handler
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from ..schemas import AllUsersResponseSchema

class AdminRepo(BaseRepo):
    
    model = User
    
    @classmethod
    @db_error_handler
    async def get_all(cls) -> list[AllUsersResponseSchema]:
        """
        Fetches all users from the database.

        Returns:
            list[User]: A list of all users in the database.
        """
        try:
            query = select(User)
            result = await db.execute(query)
            users = result.scalars().all()
            print(f"Users are {users}")
            return users
        except SQLAlchemyError as e:
            print(f"The following error occurred: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
        except Exception as e:
            print(f"The following error occurred: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")

    @classmethod
    @db_error_handler
    async def get_user_corporate(cls):
        """
        fetches all users details and their corporate details and subscription_type name
        if user has no corporate details coorporate details will be None
        if user has no subscription_type details subscription_type will be None
        """ 
        try:
            query = select(User).options(selectinload(User.corporate), selectinload(User.subscriptions).selectinload(Subscription.subscription_type), selectinload(User.role))
            result = await db.execute(query)
            users = result.scalars().all()
            print(f"Users are {users}")
            return users
        except SQLAlchemyError as e:
            print(f"The following error occurred: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
        except Exception as e:
            print(f"The following error occurred: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")