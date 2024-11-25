from datetime import datetime
from sqlalchemy import Column, Integer, String, TIMESTAMP, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.sql import text
from enum import Enum as PyEnum
from ..config import Base
from .kyc_document import KycDocument

# Enum for Verification Status
class VerificationStatus(PyEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"

class Corporate(Base):
    __tablename__ = 'corporates'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    corporate_name: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    corporate_address: Mapped[str] = mapped_column(String(255))
    verification_status: Mapped[VerificationStatus] = mapped_column(Enum(VerificationStatus), default=VerificationStatus.PENDING)
    industry: Mapped[str] = mapped_column(String(255), nullable=True)  # Field to specify the industry type
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'), server_onupdate=text('CURRENT_TIMESTAMP'))

    # Relationships
    # users = relationship("User", back_populates="corporate")
    users = relationship("User", back_populates="corporate", cascade="all, delete-orphan")
    kyc_documents = relationship("KycDocument", back_populates="corporate", cascade="all, delete")
    subscriptions = relationship("Subscription", back_populates="corporate", cascade="all, delete-orphan")
    wallet = relationship("Wallet", back_populates="corporate", cascade="all, delete-orphan")
    payment_methods = relationship("PaymentMethod", back_populates="corporate", cascade="all, delete-orphan")
    billing_details = relationship("BillingDetails", back_populates="corporate", cascade="all, delete-orphan")


    def __repr__(self):
        """Provides a detailed string representation of the Corporate object."""
        return (
            f"<Corporate(id={self.id}, name={self.corporate_name}, verification_status={self.verification_status}, "
            f"industry={self.industry}, created_at={self.created_at})>"
        )

    def __str__(self):
        """Provides a simple string representation of the Corporate object."""
        return f"Corporate: {self.corporate_name} ({self.verification_status})"