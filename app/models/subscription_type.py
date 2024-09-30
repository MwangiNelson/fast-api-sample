# models/subscription_type.py
from datetime import datetime
import logging
from typing import Optional, Dict, Any

from sqlalchemy import Boolean, Integer, String, TIMESTAMP, text, select, JSON
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import relationship, Mapped, mapped_column

from ..config import Base, db, commit_rollback
from ..schemas import SubscriptionTypeEnum
from ..utils.config.subscription_type_config import get_default_amount, get_default_duration, get_restrictions, get_page_limit, get_report_limit, get_upload_frequency, get_description

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

class SubscriptionType(Base):
    """
    Creates the subscription types table.
    """
    __tablename__ = 'subscription_types'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    amount: Mapped[int] = mapped_column(Integer)
    duration_in_days: Mapped[int] = mapped_column(Integer)  # We can set to a large number for 'unlimited' (e.g., 3650 for 10 years)
    page_limit: Mapped[Optional[int]] = mapped_column(Integer)  # No limit for Pay-As-You-Go
    report_limit: Mapped[Optional[int]] = mapped_column(Integer)  # Charge per report
    description: Mapped[str] = mapped_column(String(500))  # Plan description
    upload_frequency: Mapped[Optional[str]] = mapped_column(String(50))  # Unlimited for Pay-As-You-Go
    restriction_statement: Mapped[Dict[str, Any]] = mapped_column(JSON)  # Stores restrictions as JSON
    is_corporate: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'), server_onupdate=text('CURRENT_TIMESTAMP')
    )

    # Define relationship with the other tables
    subscription = relationship("Subscription", back_populates="subscription_type")

    def __str__(self):
        return f"SubscriptionType(name={self.name}, amount={self.amount}, duration_in_days={self.duration_in_days})"

    def __repr__(self):
        return f"<SubscriptionType(id={self.id}, name={self.name}, is_active={self.is_active})>"

    @classmethod
    async def get_or_create(cls, db: AsyncSession, type_enum: SubscriptionTypeEnum):
        """Get existing subscription type by enum or create a new one with predefined restrictions."""
        stmt = select(cls).filter_by(name=type_enum.value)
        result = await db.execute(stmt)
        existing_type = result.scalar_one_or_none()

        if not existing_type:
            if type_enum.value.startswith("corporate"):
                is_corporate = True
            else:
                is_corporate = False
            
            new_type = cls(
                name=type_enum.value,
                amount=get_default_amount(type_enum),
                duration_in_days=get_default_duration(type_enum),
                page_limit=get_page_limit(type_enum),
                report_limit=get_report_limit(type_enum),
                upload_frequency=get_upload_frequency(type_enum),
                description=get_description(type_enum),
                restriction_statement=get_restrictions(type_enum),  # Fetch structured restrictions
                is_corporate=is_corporate,
            )

            # new_type = cls(
            #     name=type_enum.value,
            #     amount=get_default_amount(type_enum),
            #     duration_in_days=get_default_duration(type_enum),
            #     restriction_statement=get_restrictions(type_enum),  # Fetch structured restrictions
            #     is_corporate=is_corporate,
            # )
            db.add(new_type)
            await commit_rollback()
            return new_type
        return existing_type
