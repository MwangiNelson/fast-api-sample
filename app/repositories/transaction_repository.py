from typing import Optional
from app.config import db
from app.repositories.base_repository import BaseRepo
from app.models.transaction import Transaction, TransactionStatus
from app.utils.error_handlers import db_error_handler

class TransactionRepo(BaseRepo):
    model = Transaction

    @classmethod
    @db_error_handler
    async def create_pending_transaction(
        cls,
        wallet_id: int,
        amount: int,
        type: str,
        billing_details_id: Optional[int] = None,
        subscription_id: Optional[int] = None
    ) -> Transaction:
        """
        Create a pending transaction with initial status as PENDING.
        """
        transaction = await cls.create(
            wallet_id=wallet_id,
            amount=amount,
            type=type,
            billing_details_id=billing_details_id,
            subcription_id=subscription_id,
            status=TransactionStatus.PENDING
        )
        return transaction

    @classmethod
    @db_error_handler
    async def update_status(cls, transaction_id: int, new_status: TransactionStatus):
        """
        Update the status of an existing transaction.
        Args:
            transaction_id: The ID of the transaction to update.
            new_status: The new status to set, as a TransactionStatus Enum.
        Raises:
            ValueError: If new_status is not a valid TransactionStatus.
        """
        # Check if the provided status is an instance of TransactionStatus
        if not isinstance(new_status, TransactionStatus):
            raise ValueError("Invalid status: new_status must be a TransactionStatus enum value.")

        await cls.update(transaction_id, status=new_status)
