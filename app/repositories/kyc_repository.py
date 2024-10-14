# app/repositories/kyc_repository.py

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.kyc_document import DocumentType, KycDocument
from app.config import db, commit_rollback
from app.repositories.base_repository import BaseRepo
from app.utils.error_handlers import db_error_handler
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

class KycRepo(BaseRepo):
    model = KycDocument

    @classmethod
    @db_error_handler
    async def create(cls, kyc_document: KycDocument) -> KycDocument:
        """
        Creates a new KYC document record in the database.

        Args:
            kyc_document (KycDocument): The KYC document object to be created.

        Returns:
            KycDocument: The created KYC document with refreshed fields.
        """
        db.add(kyc_document)
        await commit_rollback()
        await db.refresh(kyc_document)
        return kyc_document
    
    @classmethod
    @db_error_handler
    async def get_documents_by_corporate_id(cls, corporate_id: int, db: AsyncSession) -> list[KycDocument]:
        """
        Retrieves all KYC documents associated with a specific corporate ID.

        Args:
            corporate_id (int): The ID of the corporate entity.
            db (AsyncSession): The database session to execute the queries.

        Returns:
            List[KycDocument]: A list of KYC documents belonging to the corporate.
        """
        qry = select(cls.model).where(cls.model.corporate_id == corporate_id)
        result = await db.execute(qry)
        return result.scalars().all()

    @classmethod
    async def get_documents_by_user_id(cls, user_id: int, db: AsyncSession) -> list[KycDocument]:
        """
        Retrieves all KYC documents uploaded by a specific user.

        Args:
            user_id (int): The ID of the user.
            db (AsyncSession): The database session to execute the queries.

        Returns:
            List[KycDocument]: A list of KYC documents uploaded by the user.
        """
        qry = select(cls.model).where(cls.model.uploaded_by_user_id == user_id)
        result = await db.execute(qry)
        return result.scalars().all()
    
    @classmethod
    @db_error_handler
    async def list_kyc_documents(cls, corporate_id: int = None, db: AsyncSession = None) -> list[KycDocument]:
        """
        List KYC documents. Optionally filter by corporate ID.

        Args:
            corporate_id (int): The corporate ID to filter documents by.
            db (AsyncSession): Database session.

        Returns:
            list[KycDocument]: List of KYC documents.
        """
        query = select(cls.model)
        if corporate_id:
            query = query.where(cls.model.corporate_id == corporate_id)
        
        result = await db.execute(query)
        return result.scalars().all()