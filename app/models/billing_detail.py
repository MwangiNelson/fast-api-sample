from datetime import datetime
from typing import Optional

from sqlalchemy import Integer, String, TIMESTAMP, ForeignKey, Enum
from sqlalchemy.orm import relationship, Mapped, mapped_column
from sqlalchemy.sql import text
from enum import Enum as PyEnum
from ..config import Base


class BillingDetails(Base):
    __tablename__ = 'billing_details'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    billing_name: Mapped[str] = mapped_column(String(255), nullable=False)  # Name for the billing account
    corporate_id: Mapped[Optional[int]] = mapped_column(ForeignKey('corporates.id', ondelete="CASCADE"), nullable=True)  # Link to corporate if applicable
    user_id: Mapped[Optional[int]] = mapped_column(ForeignKey('users.id', ondelete="CASCADE"), nullable=True)  # Link to user if applicable
    street: Mapped[str] = mapped_column(String(255), nullable=False)  # Street address
    city: Mapped[str] = mapped_column(String(100), nullable=False)  # City
    state: Mapped[str] = mapped_column(String(100), nullable=True)  # State/Province
    postal_code: Mapped[str] = mapped_column(String(20), nullable=True)  # Postal code
    country: Mapped[str] = mapped_column(String(100), nullable=False)  # Country
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'))

    # Relationships
    corporate = relationship("Corporate", back_populates="billing_details")
    user = relationship("User", back_populates="billing_details")
    subscription = relationship("Subscription", back_populates="billing_details")
    transaction = relationship("Transaction", back_populates="billing_details")

    def __repr__(self):
        """Provides a detailed string representation of the BillingDetails object."""
        return (
            f"<BillingDetails(id={self.id}, billing_name={self.billing_name}, status={self.status}, "
            f"created_at={self.created_at})>"
        )