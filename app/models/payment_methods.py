from datetime import datetime
from sqlalchemy import Column, Integer, String, TIMESTAMP
from sqlalchemy.orm import relationship, Mapped, mapped_column
from ..config import Base
from sqlalchemy.sql import text
from sqlalchemy import ForeignKey
from sqlalchemy import Enum
from enum import Enum as PyEnum

#enum for payment method status 
class PaymentMethodStatus(PyEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    DELETED = "revoked"
    EXPIRED = "expired"

class PaymentMethodType(PyEnum):
    VISA = "visa"
    MASTERCARD = "mastercard"
    BANK_TRANSFER = "bank_transfer"
    MPESA = "mpesa"


class PaymentMethod(Base):
    __tablename__ = 'payment_methods'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.id'), nullable=True)
    corporate_id: Mapped[int] = mapped_column(Integer, ForeignKey('corporates.id', ondelete="CASCADE"), nullable=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.id', ondelete="CASCADE"), nullable=True)
    corporate_id: Mapped[int] = mapped_column(Integer, ForeignKey('corporates.id'), nullable=True)
    address: Mapped[str] = mapped_column(String(255))
    method_name: Mapped[PaymentMethodType] = mapped_column(Enum(PaymentMethodType), nullable=False)
    payment_details: Mapped[str] = mapped_column(String(255)) # e.g. card number, bank account number, etc
    status: Mapped[PaymentMethodStatus] = mapped_column(String(255), default=PaymentMethodStatus.ACTIVE)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'), server_onupdate=text('CURRENT_TIMESTAMP'))

    # Relationships
    user = relationship("User", back_populates="payment_methods")
    corporate = relationship("Corporate", back_populates="payment_methods")
