from datetime import datetime
from sqlalchemy import Column, Integer, String, TIMESTAMP
from sqlalchemy.orm import relationship, Mapped, mapped_column
from ..config import Base
from sqlalchemy.sql import text
from sqlalchemy import ForeignKey



class PaymentMethod(Base):
    __tablename__ = 'payment_methods'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey('users.id'), nullable=True)
    coroporate_id: Mapped[int] = mapped_column(Integer, ForeignKey('corporates.id'), nullable=True)
    address: Mapped[str] = mapped_column(String(255))
    method_name: Mapped[str] = mapped_column(String(255)) #e.g. visa, mastercard, bank transfer, mpesa
    payment_details: Mapped[str] = mapped_column(String(255)) # e.g. card number, bank account number, etc
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'), server_onupdate=text('CURRENT_TIMESTAMP'))

    # Relationships
    user = relationship("User", back_populates="payment_methods")
