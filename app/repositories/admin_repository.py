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
from app.models.kyc_document import KycDocument
from .base_repository import BaseRepo
from app.utils.error_handlers import db_error_handler
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from ..helpers.logging_config import get_logger
from ..schemas import AllUsersResponseSchema, CorporateSubscriptionSchema
from app.models.corporate import VerificationStatus

log = get_logger(__name__)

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
            log.error(f"The following error occurred: {e}")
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
    
    @classmethod
    @db_error_handler
    async def get_corporates(clas, verification_status):
        """
        Fetches all corporate users from the database.

        Args:
            verification_status (bool): The verification status of the corporate user.

        Returns:
            list[coporate]: A list of all corporates in the database and kyc status.
            kyc document will be None if corporate has no kyc document else it will be the kyc documents name.
        """
        try:
            query = select(User).options(
                selectinload(User.corporate).selectinload(Corporate.kyc_documents)
                ).where(User.corporate_id.is_not(None))
            if verification_status:
                query = query.where(Corporate.verification_status == verification_status)
            result = await db.execute(query)
            users = result.scalars().all()
            log.info(f"Users are {users}")
            
            return users

        except SQLAlchemyError as e:
            log.error(f"The following error occurred: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
        except Exception as e:
            log.error(f"The following error occurred: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
         