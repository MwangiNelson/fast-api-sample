# app/repositories/kyc_repository.py

from sqlalchemy.ext.asyncio import AsyncSession
from app.models.kyc_document import KycDocument
from app.config import db, commit_rollback
from app.utils.error_handlers import db_error_handler
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

class KycRepo:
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
