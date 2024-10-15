"""
This module handles all the admin database operations for the user model 
such as create, read, update, delete, etc.
"""


from app.repositories.user_repository import UserRepo
from sqlalchemy import select, delete, update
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
from sqlalchemy.exc import IntegrityError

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
    async def delete_user_by_corporate(cls, corporate_id: int) -> dict:
        """
        Deletes all users associated with a corporate.

        Args:
            corporate_id (int): The ID of the corporate.

        Returns:
            dict: A dictionary containing the message of the operation.
        """
        query = delete(User).where(User.corporate_id == corporate_id)
        await db.execute(query)
        await commit_rollback()
        return {"message": "Users deleted successfully."}
    
    @classmethod
    @db_error_handler
    async def delete_corporate(cls, corporate_id: int):
        """
        Deletes a corporate from the database.

        Args:
            corporate_id (int): The id of the corporate to delete.

        Returns:
            dict: A dictionary containing the message of the operation.
        """
        try:
            
            query = delete(Corporate).where(Corporate.id == corporate_id)
            await db.execute(query)
            await commit_rollback()
            return {"message": "Corporate deleted successfully."}
        except IntegrityError as e:
            raise HTTPException(status_code=400, detail=f"Cannot delete corporate with id {corporate_id} as it has associate with: {e}")
    
    @classmethod
    @db_error_handler
    async def update(cls, user_id: int, **kwargs):
        """
        Updates a user in the database.

        Args:
            user_id (int): The ID of the user to update.
            **kwargs: The fields to update.

        Returns:
            dict: A dictionary containing the updated user.
        """
        query = update(User).where(User.id == user_id).values(**kwargs)
        await db.execute(query)
        await commit_rollback()
        updated_user = await UserRepo.get_by_id(user_id)
        return updated_user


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
