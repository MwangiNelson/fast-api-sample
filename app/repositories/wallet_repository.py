from typing import Optional
from app.config import db, commit_rollback
from app.helpers.logging_config import get_logger
from app.repositories.base_repository import BaseRepo
from app.models.wallet import Wallet
from sqlalchemy.sql import select

from app.utils.error_handlers import db_error_handler

logger = get_logger(__name__)

class WalletRepo(BaseRepo):
    model = Wallet

    @classmethod
    @db_error_handler
    async def get_or_create_wallet(cls, user_id: Optional[int] = None, corporate_id: Optional[int] = None) -> Wallet:
        """
        Retrieve a wallet by user_id or corporate_id, or create it if it doesn't exist.
        At least one of `user_id` or `corporate_id` must be provided.

        Args:
            user_id (Optional[int]): The user ID for individual wallets.
            corporate_id (Optional[int]): The corporate ID for corporate wallets.

        Returns:
            Wallet: The retrieved or created wallet.

        Raises:
            ValueError: If neither `user_id` nor `corporate_id` is provided.
        """
        if user_id is None and corporate_id is None:
            raise ValueError("Either user_id or corporate_id must be provided.")

        logger.info(f"Retrieving or creating wallet: user_id={user_id}, corporate_id={corporate_id}")

        qry = select(Wallet)
        if user_id is not None:
            qry = qry.where(Wallet.user_id == user_id)
        if corporate_id is not None:
            qry = qry.where(Wallet.corporate_id == corporate_id)

        # Execute the query
        result = await db.execute(qry)
        wallet = result.scalar_one_or_none()

        if wallet:
            return wallet

        # Create a new wallet
        wallet = await cls.create(
            user_id=user_id,
            corporate_id=corporate_id,
            balance=0,  # Initializes with a zero balance
            currency="KES"  # Sets default currency
        )
        return wallet


    @classmethod
    async def update_wallet_balance(cls, wallet_id: int, amount: int, increase: bool = True):
        """
        Update the wallet balance based on transaction amount. Increase or decrease balance.
        """
        if wallet_id < 0:
            raise ValueError("wallet_id must be a non-negative integer.")
        if amount <= 0:
            raise ValueError("Amount must be a positive integer.")
        wallet = await cls.get_by_id(wallet_id)
        if not wallet:
            raise ValueError("Wallet not found")

        # Adjusts balance
        wallet.balance += amount if increase else -amount
        await commit_rollback()
        return wallet
