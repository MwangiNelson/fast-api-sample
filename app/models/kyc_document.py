from sqlalchemy import Integer, String, TIMESTAMP, ForeignKey, Enum, func, text
from sqlalchemy.orm import relationship, Mapped, mapped_column
from datetime import datetime
from enum import Enum as PyEnum
from ..config import Base

class DocumentStatus(PyEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

class DocumentType(PyEnum):
    # Individual Documents
    IDENTITY_DOCUMENT = "Identity Document"  # ID or Passport
    INDIVIDUAL_PIN = "Individual PIN"        # Tax identification
    ADDRESS_PROOF = "Address Proof"          # Billing
    
    # Corporate Documents
    CERTIFICATE_OF_INCORPORATION = "Certificate of Incorporation"
    COMPANY_PIN = "Company PIN"              # Corporate tax identification
    COMPANY_ADDRESS = "Company Address"      # Address document


class KycDocument(Base):
    __tablename__ = 'kyc_documents'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    corporate_id: Mapped[int] = mapped_column(ForeignKey('corporates.id', ondelete="CASCADE"), index=True, nullable=True)
    uploaded_by_user_id: Mapped[int] = mapped_column(ForeignKey('users.id', ondelete="CASCADE"), nullable=False)  # Tracks who uploaded the document
    document_type: Mapped[DocumentType] = mapped_column(Enum(DocumentType), nullable=False)
    file_path: Mapped[str] = mapped_column(String(255))
    status: Mapped[DocumentStatus] = mapped_column(Enum(DocumentStatus), default=DocumentStatus.PENDING)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'), onupdate=func.now())

    # Relationships
    corporate = relationship("Corporate", back_populates="kyc_documents")
    uploaded_by_user = relationship("User")

    def __repr__(self):
        """Provides a detailed string representation of the KycDocument object."""
        return (
            f"<KycDocument(id={self.id}, document_type={self.document_type}, status={self.status}, "
            f"uploaded_by_user_id={self.uploaded_by_user_id}, created_at={self.created_at}, updated_at={self.updated_at})>"
        )
    
    def to_dict(self):
        """Converts the KycDocument object into a dictionary."""
        return {
            "id": self.id,
            "document_type": self.document_type,
            "corporate_id": self.corporate_id,
            "file_path": self.file_path,
            "status": self.status.value,
            "uploaded_at": self.created_at
        }