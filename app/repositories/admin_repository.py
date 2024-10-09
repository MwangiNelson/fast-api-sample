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
            return users
        except SQLAlchemyError as e:
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
        except Exception as e:
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
    

    @classmethod
    @db_error_handler
    async def get_corporates(cls, verification_status)-> list[Corporate]:
        """
        Fetches all corporate users from the database.

        Args:
            verification_status (bool): The verification status of the corporate user.

        Returns:
            list[corporate]: A list of all corporates in the database and kyc status.
            kyc document will be None if corporate has no kyc document else it will be the kyc documents name.
        """
        query = select(Corporate).options(selectinload(Corporate.kyc_documents))
        if verification_status:
            query = query.where(Corporate.verification_status == verification_status)
        result = await db.execute(query)
        corporates = result.scalars().all()
        
        return corporates


    @classmethod
    @db_error_handler
    async def delete_user(cls, user_id: int):
        """
        Deletes a user from the database.

        Args:
            user_id (int): The id of the user to delete.

        Returns:
            None
        """
        query = select(User).where(User.id == user_id)
        result = await db.execute(query)
        user = result.scalar()
        if not user:
            raise HTTPException(status_code=404, detail=f"User with id {user_id} not found.")
        await db.delete(user)
        await commit_rollback()
        return None