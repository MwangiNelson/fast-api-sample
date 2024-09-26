from app.config import commit_rollback
from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.payment_methods import PaymentMethod
from app.helpers.logging_config import get_logger
from app.utils.error_handlers import db_error_handler

logger = get_logger(__name__)

class PaymentMethodRepo:
    """
    Repository class to interact with the PaymentMethod model in the database.
    Provides methods for adding and retrieving payment methods.
    """
    
    @classmethod
    @db_error_handler
    async def create(cls, session: AsyncSession, payment_method: PaymentMethod) -> PaymentMethod:
        """
        Add a new payment method to the database.

        Args:
            session (AsyncSession): The database session.
            payment_method (PaymentMethod): The payment method instance to be added.

        Returns:
            PaymentMethod: The added payment method.
        """
        session.add(payment_method)
        await commit_rollback()
        await session.refresh(payment_method)
        logger.info(f"Payment method added successfully with ID: {payment_method.id}")
        return payment_method

    @classmethod
    @db_error_handler
    async def get_by_corporate_id(cls, session: AsyncSession, corporate_id: int) -> list[PaymentMethod]:
        """
        Retrieve all payment methods associated with a given corporate ID.

        Args:
            session (AsyncSession): The database session.
            corporate_id (int): The ID of the corporate to fetch payment methods for.

        Returns:
            list[PaymentMethod]: A list of payment methods associated with the corporate.
        """
        query = select(PaymentMethod).where(PaymentMethod.corporate_id == corporate_id)
        result = await session.execute(query)
        payment_methods = result.scalars().all()
        logger.info(f"Fetched {len(payment_methods)} payment methods for corporate ID: {corporate_id}")
        return payment_methods

    @classmethod
    @db_error_handler
    async def get_by_id(cls, session: AsyncSession, payment_method_id: int) -> PaymentMethod:
        """
        Fetch a specific payment method by its ID. Raises an exception if not found.

        Args:
            session (AsyncSession): The database session.
            payment_method_id (int): The ID of the payment method to retrieve.

        Raises:
            HTTPException: If the payment method is not found.

        Returns:
            PaymentMethod: The payment method object.
        """
        query = select(PaymentMethod).where(PaymentMethod.id == payment_method_id)
        result = await session.execute(query)
        payment_method = result.scalar_one_or_none()

        if not payment_method:
            logger.warning(f"Payment method with ID: {payment_method_id} not found")
            raise HTTPException(status_code=404, detail="Payment method not found.")
        
        logger.info(f"Payment method found with ID: {payment_method_id}")
        return payment_method


    @classmethod
    @db_error_handler
    async def delete_by_id(cls, session: AsyncSession, payment_method_id: int) -> None:
        """
        Deletes a payment method by its ID. Raises an exception if not found.

        Args:
            session (AsyncSession): The database session.
            payment_method_id (int): The ID of the payment method to delete.

        Raises:
            HTTPException: If the payment method is not found.
        """
        # Fetches the payment method. `get_by_id` will raise an exception if not found.
        payment_method = await cls.get_by_id(session, payment_method_id)

        # Deletes the payment method and commits the change
        await session.delete(payment_method)
        await commit_rollback()
        
        logger.info(f"Payment method with ID: {payment_method_id} deleted successfully.")


        
    @classmethod
    @db_error_handler
    async def update(cls, session: AsyncSession, payment_method: PaymentMethod) -> PaymentMethod:
        """
        Update an existing payment method in the database.

        Args:
            session (AsyncSession): The database session.
            payment_method (PaymentMethod): The payment method instance with updated attributes.

        Returns:
            PaymentMethod: The updated payment method.
        """
        # The session will track the changes to the payment_method object
        await commit_rollback()
        await session.refresh(payment_method)
        logger.info(f"Payment method with ID: {payment_method.id} updated successfully.")
        return payment_method
