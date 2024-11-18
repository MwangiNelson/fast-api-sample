from datetime import datetime
from typing import Optional

from sqlalchemy import text, ForeignKey
from sqlalchemy.dialects.mysql import VARCHAR, TIMESTAMP
from sqlalchemy.orm import Mapped, mapped_column, relationship
from .corporate import Corporate
from .api_key import ApiKey
from .subscription import Subscription
from .payment_methods import PaymentMethod
from .wallet import Wallet
from ..config import Base




class User(Base):
    """
    Represents a user in the system with personal details, account status, and relationships 
    to other entities like roles, subscriptions, and corporate accounts.

    Note:
        This model may be expanded in the future to include additional fields 
        and relationships as the system evolves (e.g., statements, transaction history).
    """
    
    __tablename__ = 'users'
    
    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    fname: Mapped[str] = mapped_column(VARCHAR(255))
    lname: Mapped[str] = mapped_column(VARCHAR(255))
    email: Mapped[str] = mapped_column(VARCHAR(255), unique=True)
    password_hash: Mapped[str] = mapped_column(VARCHAR(255))
    role_id: Mapped[int] = mapped_column(ForeignKey("roles.id"))
    corporate_id: Mapped[Optional[int]] = mapped_column(ForeignKey(Corporate.id, ondelete="CASCADE"), nullable=True)
    verified: Mapped[bool] = mapped_column(default=False, nullable=False)
    is_blocked: Mapped[bool] = mapped_column(default=False, nullable=False)  # New field
    intasend_customer_id: Mapped[Optional[str]] = mapped_column(VARCHAR(255), nullable=True)  # IntaSend customer ID
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP'))
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))
    reset_code: Mapped[str] = mapped_column(VARCHAR(255), nullable=True)
    reset_code_expires: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=True)
    refresh_token: Mapped[str] = mapped_column(VARCHAR(255), nullable=True)
    refresh_token_expires: Mapped[datetime] = mapped_column(TIMESTAMP, nullable=True)

    
    # define user relationship with other tables
    role = relationship("Role", back_populates="users")
    corporate = relationship("Corporate", back_populates="users")
    subscriptions = relationship("Subscription", back_populates="user", cascade="all, delete-orphan")
    api_key = relationship("ApiKey", back_populates="user", cascade="all, delete-orphan")
    wallet = relationship("Wallet", back_populates="user", cascade="all, delete-orphan")
    payment_methods = relationship("PaymentMethod", back_populates="user", cascade="all, delete-orphan")
    billing_details = relationship("BillingDetails", back_populates="user", uselist=False, cascade="all, delete-orphan")

    def __repr__(self):
        """Provides a detailed string representation of the User object."""
        return (
            f"<User(id={self.id}, fname={self.fname}, lname={self.lname}, email={self.email}, "
            f"verified={self.verified}, role_id={self.role_id}, corporate_id={self.corporate_id})>"
        )

    def __str__(self):
        """Provides a simple string representation of the User object."""
        return f"User: {self.fname} {self.lname} ({self.email})"
    
    def is_corporate_user(self):
        """Check if the user belongs to a corporate."""
        return self.corporate_id is not None