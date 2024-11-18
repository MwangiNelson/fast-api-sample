from typing import Optional

from sqlalchemy import select
from app.config import db
from app.repositories.base_repository import BaseRepo
from app.models.transaction import Transaction, TransactionStatus
from app.utils.error_handlers import db_error_handler
from sqlalchemy.sql import select

class TransactionRepo(BaseRepo):
    model = Transaction

    @classmethod
    @db_error_handler
    async def get_by_api_ref(cls, api_ref: str) -> Optional[Transaction]:
        """
        Fetches a transaction from the database using its `api_ref`.

        Args:
            api_ref (str): The API reference ID of the transaction to be fetched.

        Returns:
            Optional[Transaction]: The transaction with the specified `api_ref`, or None if not found.
        """
        query = select(cls.model).where(cls.model.api_ref == api_ref)
        result = await db.execute(query)
        return result.scalars().one_or_none()
