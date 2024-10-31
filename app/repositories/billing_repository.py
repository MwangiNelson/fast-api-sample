from typing import Optional

from sqlalchemy import select
from app.config import db, commit_rollback
from app.models.billing_detail import BillingDetails
from app.models.role import Role
from .base_repository import BaseRepo
from app.utils.error_handlers import db_error_handler
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from datetime import datetime, timezone


class BillingRepo(BaseRepo):
    
    model = BillingDetails

    @classmethod
    @db_error_handler
    async def get_billing_details(cls, user_id: int) -> BillingDetails | None:
        """
        Fetches billing details for a user.

        Args:
            user_id (int): The ID of the user whose billing details are to be fetched.

        Returns:
            BillingDetails | None: The billing details of the user, or None if not found.
        """
        query = select(BillingDetails).where(BillingDetails.user_id == user_id)
        return (await db.execute(query)).scalar_one_or_none()
    
    @classmethod
    @db_error_handler
    async def create(cls, billing: BillingDetails) -> BillingDetails:
        """
        Creates a new billing account.

        Args:
            billing (BillingDetails): The billing details to be created.

        Returns:
            BillingDetails: The newly created billing details.
        """
        db.add(billing)
        await commit_rollback()
        return billing