from datetime import datetime
from sqlalchemy import Column, Integer, String, ForeignKey, TIMESTAMP
from sqlalchemy.orm import relationship, Mapped, mapped_column
from ..config import Base
from sqlalchemy.sql import text

from .subscription import Subscription

class Transaction(Base):
    __tablename__ = 'transactions'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    wallet_id: Mapped[int] = mapped_column(Integer, ForeignKey('wallets.id'), nullable=False)
    amount: Mapped[int] = mapped_column(Integer, nullable=False) #This will act as a the balance of the wallet
    type: Mapped[str] = mapped_column(String(255), nullable=False) # credit or debit
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'))
    subcription_id: Mapped[int] = mapped_column(Integer, ForeignKey('subscriptions.id'), nullable=True)

    # Relationships
    wallet = relationship("Wallet", back_populates="transactions")
    subscription = relationship("Subscription", back_populates="transactions")