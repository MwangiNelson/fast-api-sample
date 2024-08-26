"""
This module handles all the database operations for the user model
such as create, read, update, delete, etc.
"""

from sqlalchemy import select, update, delete
from app.config import db, commit_rollback
from app.models import user
from app.models.user import User
from .base_repositories import BaseRepo

class UserRepo(BaseRepo):
    
    model = user.User

    @staticmethod
    async def get_by_email(email: str):
        """
        method to fetch a user by email
        args:
            email: the email of the user to be fetched
        returns:
            the user with the specified email
        """
        query = select(User).where(User.email == email)
        return (await db.execute(query)).scalar_one_or_none()
    

    @staticmethod
    async def get_by_id(id: int):
        """
        method to fetch a user by id
        args:
            id: the id of the user to be fetched
        returns:
            the user with the specified id
        """
        query = select(user.User).where(user.User.id == id)
        return (await db.execute(query)).scalar_one_or_none()
    
    @staticmethod
    async def update_password(email: str, password: str):
        """
        method to update a user's password
        args:
            user_id: the id of the user to be updated
            password: the new password
        returns:
            the updated user
        """
        query = update(User).where(User.email==email).values(password=password)
        await db.execute(query)
        await commit_rollback()
    
    @staticmethod
    async def create(user):
        """
        method to create a user
        args:
            user_data: the user data to be created
        returns:
            the created user
        the user is created and then refreshed to get the id, name and email
        """
        db.add(user)
        await commit_rollback()
        await db.refresh(user, ['id', 'name', 'email'])

        return user

    
    @staticmethod
    async def delete(user_id: int):
        """
        method to delete a user
        args:
            user_id: the id of the user to be deleted
        returns:
            the deleted user
        """
        query = delete(user.User).where(user.User.id == user_id)
        return await commit_rollback(query)
    

    @staticmethod
    async def update(user_id: int, **kwargs):
        """
        method to update a user
        args:
            user_id: the id of the user to be updated
            kwargs: the fields and values to be updated
        returns:
            the updated user
        """
        query = update(user.User).where(user.User.id == user_id).values(**kwargs)
        await db.execute(query)
        await commit_rollback()

    @staticmethod
    async def send_code(email, reset_code, expire_date):
        query = update(User).where(User.email==email).values(reset_code=reset_code,reset_code_expires=expire_date)
        await db.execute(query)
        await commit_rollback()