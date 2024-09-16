# app/repositories/corporate_repo.py

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException
from app.config import db, commit_rollback
from app.models.corporate import Corporate
from app.utils.error_handlers import db_error_handler
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

class CorporateRepo:
    model = Corporate

    @classmethod
    @db_error_handler
    async def create(cls, corporate: Corporate) -> Corporate:
        """
        Creates a new corporate record in the database.

        Args:
            corporate (Corporate): The corporate object to be created.

        Returns:
            Corporate: The created corporate with refreshed fields.
        """
        db.add(corporate)
            
        # Commit and refresh the corporate to get updated fields
        await commit_rollback()
        await db.refresh(corporate, ['id', 'corporate_name', 'corporate_address', 'industry', 'verification_status', 'created_at', 'updated_at'])
        return corporate
    
    @classmethod
    @db_error_handler
    async def get_by_id(cls, corporate_id: int) -> Corporate | None:
        """
        Fetches a corporate by ID.

        Args:
            corporate_id (int): The ID of the corporate to be fetched.

        Returns:
            Corporate | None: The corporate with the specified ID, or None if not found.
        """
        query = select(Corporate).where(Corporate.id == corporate_id)
        result = await db.execute(query)
        return result.scalar_one_or_none()
        