from typing import Optional
from app.config import db, commit_rollback
from app.repositories.base_repository import BaseRepo
from app.models.wallet import Wallet
from sqlalchemy.sql import select

class WalletRepo(BaseRepo):
    model = Wallet

    @classmethod
    async def get_or_create_wallet(cls, user_id: int, corporate_id: Optional[int] = None, create_if_not_exists: bool = True):
        # """
        # Retrieve a wallet by user_id (and optional corporate_id), or create it if it doesn't exist.
        # """
        # if user_id < 0:
        #     raise ValueError("user_id must be a non-negative integer.")
        # if corporate_id is not None and corporate_id < 0:
        #     raise ValueError("corporate_id must be a non-negative integer if provided.")
        # qry = select(Wallet).where(Wallet.user_id == user_id)
        # if corporate_id:
        #     qry = qry.where(Wallet.corporate_id == corporate_id)

        # result = await db.execute(qry)
        # wallet = result.scalar_one_or_none()

        # if wallet:
        #     return wallet

        # # Create new wallet with default balance of 0
        # wallet = await cls.create(
        #     user_id=user_id,
        #     corporate_id=corporate_id,
        #     balance=0,  # Initializes with a zero balance
        #     currency="KES"  # Sets default currency
        # )
        # return wallet
    

        """
        Retrieve a wallet by user_id (and optional corporate_id).
        If create_if_not_exists is True, create it if it doesn't exist.
        """
        if user_id < 0:
            raise ValueError("user_id must be a non-negative integer.")
        if corporate_id is not None and corporate_id < 0:
            raise ValueError("corporate_id must be a non-negative integer if provided.")
        qry = select(Wallet).where(Wallet.user_id == user_id)
        if corporate_id:
            qry = qry.where(Wallet.corporate_id == corporate_id)

        result = await db.execute(qry)
        wallet = result.scalar_one_or_none()

        if wallet:
            return wallet

        if create_if_not_exists:
            # Create new wallet with default balance of 0
            wallet = await cls.create(
                user_id=user_id,
                corporate_id=corporate_id,
                balance=0,
                currency="KES"
            )
            return wallet

        return None  # Return None if wallet does not exist and creation is not all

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
