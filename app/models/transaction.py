from datetime import datetime
from typing import Optional
import uuid
from sqlalchemy import Column, Integer, String, ForeignKey, TIMESTAMP, Enum
from sqlalchemy.orm import relationship, Mapped, mapped_column
from ..config import Base
from sqlalchemy.sql import text

from .subscription import Subscription

from enum import Enum as PyEnum

class TransactionType(PyEnum):
    DEBIT = "debit"
    CREDIT = "credit"

class TransactionStatus(PyEnum):
    PENDING = "pending"
    SUCCESSFUL = "successful"
    FAILED = "failed"

class Transaction(Base):
    __tablename__ = 'transactions'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    wallet_id: Mapped[int] = mapped_column(Integer, ForeignKey('wallets.id', ondelete="CASCADE"), nullable=False)
    billing_details_id: Mapped[Optional[int]] = mapped_column(ForeignKey('billing_details.id', ondelete="CASCADE"), nullable=True)
    amount: Mapped[int] = mapped_column(Integer, nullable=False)
    type: Mapped[TransactionType] = mapped_column(Enum(TransactionType), nullable=False)
    # API reference (internal tracking)
    api_ref: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, default=lambda: str(uuid.uuid4()))
    # Invoice ID (IntaSend's unique identifier)
    invoice_id: Mapped[Optional[str]] = mapped_column(String(36), unique=True, nullable=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'))
    subscription_id: Mapped[int] = mapped_column(Integer, ForeignKey('subscriptions.id', ondelete="CASCADE"), nullable=True)
    status: Mapped[TransactionStatus] = mapped_column(Enum(TransactionStatus), default=TransactionStatus.PENDING.value)
    # Relationships
    wallet = relationship("Wallet", back_populates="transactions")
    subscription = relationship("Subscription", back_populates="transactions")
    billing_details = relationship("BillingDetails", back_populates="transaction")

