"""
This module handles all the database operations for the subscription model
such as create, read, update, delete, etc.
"""

from sqlalchemy import select
from app.config import db, commit_rollback
from app.models.subscription import Subscription
from app.models.subscription_type import SubscriptionType
from app.models.role import Role
from .base_repository import BaseRepo
from app.utils.error_handlers import db_error_handler
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from datetime import datetime, timezone


class SubscriptionRepo(BaseRepo):
    
    model = Subscription

    @classmethod
    @db_error_handler
    async def get_subscription_types(cls) -> list[SubscriptionType]:
        """
        Fetches all subscription types from the database.

        Returns:
            list[SubscriptionType]: A list of all subscription types.
        """
        try:
            query = select(SubscriptionType)
            return (await db.execute(query)).scalars().all()
        except SQLAlchemyError as e:
            print(f"The following error occurred: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
    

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
    

    @classmethod
    @db_error_handler
    async def create(cls, subscription: Subscription) -> Subscription:
        """
        Creates a new subscription record in the database.

        Args:
            subscription (Subscription): The subscription object to be created.

        Returns:
            Subscription: The created subscription with refreshed fields (e.g., id, name, email).
        """
        # Add the subscription to the session
        try:
            db.add(subscription)
            
            # Commit and refresh subscription to get updated fields
            await commit_rollback()
            await db.refresh(subscription, ['id', 'user_id', 'subscription_type_id', 'start_date', 'end_date', 'status', 'created_at'])
            return subscription
        except SQLAlchemyError as e:
            print(f"The following sqlalchemy error occurred on subscription repo create: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
        except Exception as e:
            print(f"The following exception error occured on subscription repo create: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
        

    @classmethod
    @db_error_handler
    async def get_active_subscription(cls, user_id: int) -> Subscription | None:
        """
        Fetches the active subscription for a user.

        Args:
            user_id (int): The ID of the user whose subscription is to be fetched.

        Returns:
            Subscription | None: The active subscription for the user, or None if not found.
        """
        try:
            query = select(Subscription).where(
                (Subscription.user_id == user_id) &
                (Subscription.status == "ACTIVE") &
                (Subscription.end_date > datetime.now(timezone.utc))
            )
            return (await db.execute(query)).scalar_one_or_none()
        except SQLAlchemyError as e:
            print(f"The following error occurred: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
        except Exception as e:
            print(f"The following error occurred: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
    

    @classmethod
    @db_error_handler
    async def assign_free_subscription(cls, user_id: int) -> Subscription:
        """
        Assigns a free subscription to a user if they do not already have an active subscription.
        this will enable the user to access the platform for free for unlimited time but with limited features and requests.

        Args:
            user_id (int): The ID of the user to assign the free subscription to.

        Returns:
            Subscription: The created free subscription.
        """
        try:

            # Check if the user already has an active subscription
            active_subscription = await cls.get_active_subscription(user_id)
            if active_subscription:
                raise HTTPException(status_code=400, detail="User already has an active subscription.")

            # Fetch the free subscription type
            free_subscription_type = await cls.get_subscription_type_by_name("Free")
            if not free_subscription_type:
                raise HTTPException(status_code=500, detail="Free subscription type not found.")
            
            # Create a new subscription object
            new_subscription = Subscription(
                user_id=user_id,
                subscription_type_id=free_subscription_type.id,
                start_date=datetime.now(timezone.utc),
                end_date=datetime.now(timezone.utc),
                status="ACTIVE"
            )
            
            # Add the subscription to the session
            db.add(new_subscription)
            
            # Commit and refresh subscription to get updated fields
            await commit_rollback()
            await db.refresh(new_subscription, ['id', 'user_id', 'subscription_type_id', 'start_date', 'end_date', 'status', 'created_at'])
            return new_subscription
        except SQLAlchemyError as e:
            print(f"The following error occurred: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")
        except Exception as e:
            print(f"The following error occurred: {e}")
            raise HTTPException(status_code=500, detail="An unexpected error occurred.")