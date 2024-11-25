"""
This module handles all the database operations for the subscription model
such as create, read, update, delete, etc.
"""
from typing import Optional

from sqlalchemy import select
from app.config import db, commit_rollback
from app.helpers.logging_config import get_logger
from app.models.subscription import Subscription, SubscriptionStatus
from app.models.subscription_type import SubscriptionType
from app.models.role import Role
from app.schemas import SubscriptionTypeEnum
from .base_repository import BaseRepo
from app.utils.error_handlers import db_error_handler
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from datetime import datetime, timedelta, timezone

logger = get_logger(__name__)

class SubscriptionRepo(BaseRepo):
    
    model = Subscription

    @classmethod
    @db_error_handler
    async def get_subscription_types(cls, is_corporate: Optional[bool] = None) -> list[SubscriptionType]:
        """
        Fetches all subscription types from the database.

        Returns:
            list[SubscriptionType]: A list of all subscription types.
        """
        query = select(SubscriptionType)
        if is_corporate is not None:
            query = query.where(SubscriptionType.is_corporate == is_corporate)

        result = await db.execute(query)
        return result.scalars().all()

    @classmethod
    @db_error_handler
    async def get_subscription_type_by_name(cls, name: str) -> SubscriptionType | None:
        """
        Fetches a subscription type by name.

        Args:
            name (str): The name of the subscription type to be fetched.

        Returns:
            SubscriptionType | None: The subscription type with the specified name, or None if not found.
        """
        try:
            query = select(SubscriptionType).where(SubscriptionType.name == name)
            return (await db.execute(query)).scalar_one_or_none()
        except SQLAlchemyError as e:
            print(f"The following error occurred: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
        except Exception as e:
            print(f"The following error occurred: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
        

    @classmethod
    @db_error_handler
    async def get_user_subscriptions(cls, user_id: int, status: Optional[SubscriptionStatus] = None):
        """
        Fetches all subscriptions belonging to a user from the database based on the provided status.

        Args:
            user_id (int): The ID of the user whose subscriptions are to be fetched.

        Returns:
            list[Subscription]: A list of subscriptions for the user. based on the status provided if any
            if active, it returns all active subscriptions that have not expired

        """
        query = select(Subscription).where(Subscription.user_id == user_id)
        
        if status:
            query = query.where(Subscription.status == status)

        if status == SubscriptionStatus.ACTIVE:
            query = query.where(Subscription.end_date > datetime.now(timezone.utc))

        result = await db.execute(query)
        return result.scalars().all()

        
    @classmethod
    @db_error_handler
    async def assign_free_subscription(cls, user_id: int) -> Subscription:
        """
        Assigns a free subscription to a user if they do not already have an active free subscription.

        Args:
            user_id (int): The ID of the user to assign the free subscription to.

        Returns:
            Subscription: The created free subscription.

        Raises:
            HTTPException: If the user already has an active free subscription.
        """
        # Fetch active subscriptions for the user
        active_subscriptions = await cls.get_user_subscriptions(user_id)
        
        # Fetch the free subscription type using the enum
        free_subscription_type = await cls.get_subscription_type_by_name(SubscriptionTypeEnum.FREE.value)
        if not free_subscription_type:
            raise HTTPException(
                status_code=500,
                detail="Free subscription type not found."
            )

        # Check if the user already has an active free subscription
        if any(sub.subscription_type_id == free_subscription_type.id for sub in active_subscriptions):
            raise HTTPException(
                status_code=409,
                detail="User already has an active free subscription."
            )
            
        # Calculate the end_date based on the free subscription's duration_in_days
        end_date = datetime.now(timezone.utc) + timedelta(days=free_subscription_type.duration_in_days)

        # Assign the free subscription
        new_subscription = await cls.create(
            user_id=user_id,
            subscription_type_id=free_subscription_type.id,
            start_date=datetime.now(timezone.utc),
            end_date=end_date,
            status=SubscriptionStatus.ACTIVE.value,
        )

        return new_subscription

    @classmethod
    @db_error_handler
    async def get_by_user_id_and_type(cls, user_id: int, subscription_type_name: str) -> Subscription | None:
        """
        Retrieves a specific subscription type for a user.

        Args:
            user_id (int): The ID of the user whose subscription is to be retrieved.
            subscription_type_name (str): The name of the subscription type (e.g., 'pay_as_you_go').

        Returns:
            Subscription | None: The matching subscription or None if not found.
        """
        query = select(Subscription).join(SubscriptionType).where(
            Subscription.user_id == user_id,
            SubscriptionType.name == subscription_type_name
        )
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    @classmethod
    @db_error_handler
    async def get_subscription_by_id_with_type(cls, subscription_id: int) -> Optional[Subscription]:
        """
        Fetches a subscription using its ID along with its type information in a single query.
        
        Args:
            subscription_id (int): The subscription ID.
        
        Returns:
            Optional[Subscription]: The subscription with loaded relationships, or None if not found.
        """
        query = select(cls.model).options(
            selectinload(cls.model.subscription_type)
        ).where(cls.model.id == subscription_id)
        
        result = await db.execute(query)
        return result.scalar_one_or_none()
    
    @classmethod
    @db_error_handler
    async def has_active_subscription_of_type(cls, user_id: int, subscription_type_id: int) -> bool:
        """
        Check if a user has an active subscription of a specific type.
        
        Args:
            user_id (int): The ID of the user
            subscription_type_id (int): The subscription type to check
            
        Returns:
            bool: True if an active subscription exists, False otherwise
        """
        query = select(Subscription).where(
            (Subscription.user_id == user_id) &
            (Subscription.status == SubscriptionStatus.ACTIVE.value) &
            (Subscription.subscription_type_id == subscription_type_id) &
            (Subscription.end_date > datetime.now(timezone.utc))
        )
        result = await db.execute(query)
        return result.scalar() is not None
    
