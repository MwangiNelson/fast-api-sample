from sqlalchemy import Integer, String, TIMESTAMP, ForeignKey, Enum, text
from sqlalchemy.orm import relationship, Mapped, mapped_column
from datetime import datetime
from enum import Enum as PyEnum
from ..config import Base

class DocumentStatus(PyEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

class DocumentType(PyEnum):
    IDENTITY_DOCUMENT = "Identity Document"
    ADDRESS_PROOF = "Address Proof"
    COMPANY_REGISTRATION = "Company Registration"
    TAX_DOCUMENT = "Tax Document"
    BANK_STATEMENT = "Bank Statement"
    AUDIT_REPORT = "Audit Report"
    INSURANCE_POLICY = "Insurance Policy"
    BUSINESS_LICENSE = "Business License"

class KycDocument(Base):
    __tablename__ = 'kyc_documents'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    corporate_id: Mapped[int] = mapped_column(ForeignKey('corporates.id'), index=True)
    document_type: Mapped[DocumentType] = mapped_column(Enum(DocumentType), nullable=False)
    file_path: Mapped[str] = mapped_column(String(255))
    status: Mapped[DocumentStatus] = mapped_column(Enum(DocumentStatus), default=DocumentStatus.PENDING)
    uploaded_by_user_id: Mapped[int] = mapped_column(ForeignKey('users.id'), nullable=True)  # Tracks who uploaded the document
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))

    # Relationships
    corporate = relationship("Corporate", back_populates="kyc_documents")
    uploaded_by_user = relationship("User")

    def __repr__(self):
        """Provides a detailed string representation of the KycDocument object."""
        return (
            f"<KycDocument(id={self.id}, document_type={self.document_type}, status={self.status}, "
            f"uploaded_by_user_id={self.uploaded_by_user_id}, created_at={self.created_at})>"
        )
