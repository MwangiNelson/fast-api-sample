# app/repositories/corporate_repo.py

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException
from app.config import db, commit_rollback
from app.models.corporate import Corporate, VerificationStatus
from app.models.kyc_document import DocumentStatus, DocumentType
from app.repositories.base_repository import BaseRepo
from app.repositories.kyc_repository import KycRepo
from app.utils.error_handlers import db_error_handler
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)
REQUIRED_DOCUMENT_TYPES = [
    DocumentType.COMPANY_PIN,
    DocumentType.COMPANY_ADDRESS,
    DocumentType.CERTIFICATE_OF_INCORPORATION
]

class CorporateRepo(BaseRepo):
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
    
    @classmethod
    @db_error_handler
    async def update_verification_status_based_on_kyc_documents(cls, corporate: Corporate):
        """
        Updates the verification status of a corporate based on the status of all related KYC documents.

        Args:
            corporate (Corporate): The corporate entity whose verification status needs to be updated.
        """
        # Fetches all KYC documents for this corporate
        kyc_documents = await KycRepo.get_documents_by_corporate_id(corporate.id, db)

        if not kyc_documents:
            raise HTTPException(status_code=404, detail="No KYC documents found for the given corporate.")

        # If the corporate is already approved, prevent further document rejection
        if corporate.verification_status == VerificationStatus.APPROVED:
            logger.info(f"Corporate ID {corporate.id} is already APPROVED. No further document status updates allowed.")
            return

        # Get a list of tuples with document type as a string and status for each document
        statuses = [(str(doc.document_type.value), doc.status) for doc in kyc_documents]

        # Checks if any document is rejected. If yes, immediately rejects the corporate.
        if any(status == DocumentStatus.REJECTED for _, status in statuses):
            rejected_doc = next((doc_type for doc_type, status in statuses if status == DocumentStatus.REJECTED), None)
            new_status = VerificationStatus.REJECTED
            logger.info(
                f"Corporate ID {corporate.id} status will be updated to REJECTED since the document '{rejected_doc}' was rejected."
            )
            await cls.update(corporate.id, verification_status=new_status)
            return

        # Checks if all required documents are uploaded
        missing_documents = [str(doc_type.value) for doc_type in REQUIRED_DOCUMENT_TYPES if str(doc_type.value) not in dict(statuses)]
        if missing_documents:
            # If there are missing documents, sets status to PENDING and logs it
            logger.info(
                f"Corporate ID {corporate.id} status remains PENDING since these documents are missing: "
                f"{', '.join(missing_documents)}."
            )
            new_status = VerificationStatus.PENDING
            await cls.update(corporate.id, verification_status=new_status)
            return

        # Checks if all documents are approved. If yes, updates the corporate status to APPROVED.
        if all(status == DocumentStatus.APPROVED for _, status in statuses):
            new_status = VerificationStatus.APPROVED
            logger.info(
                f"Corporate ID {corporate.id} status will be updated to APPROVED since all documents have passed approval."
            )
        else:
            approved_docs = [doc_type for doc_type, status in statuses if status == DocumentStatus.APPROVED]
            pending_docs = [doc_type for doc_type, status in statuses if status == DocumentStatus.PENDING]

            new_status = VerificationStatus.PENDING
            logger.info(
                f"Corporate ID {corporate.id} status will be updated to PENDING due to mixed document statuses: "
                f"Approved: {', '.join(approved_docs)}, Pending: {', '.join(pending_docs)}."
            )

        # Updates the corporate status in the database
        await cls.update(corporate.id, verification_status=new_status)