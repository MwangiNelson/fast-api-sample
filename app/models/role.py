from sqlalchemy import Column, Integer, String, JSON
from sqlalchemy.orm import relationship, Mapped, mapped_column
from ..config import Base
from sqlalchemy.sql import text
from sqlalchemy import TIMESTAMP
from datetime import datetime

class Role(Base):
    __tablename__ = 'roles'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    role_name: Mapped[str] = mapped_column(String(255), unique=True)
    permissions: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'))
    updated_at: Mapped[datetime] = mapped_column(TIMESTAMP, server_default=text('CURRENT_TIMESTAMP'), server_onupdate=text('CURRENT_TIMESTAMP'))

    # Relationships
    users = relationship("User", back_populates="role")

    def __repr__(self):
        """Provides a detailed representation of the Role object, useful for debugging."""
        permissions_summary = {k: len(v) for k, v in self.permissions.items()}
        return f"<Role(id={self.id}, role_name='{self.role_name}', permissions={permissions_summary})>"

    def __str__(self):
        """Provides a simple string representation of the Role object."""
        return f"Role: {self.role_name} with {len(self.permissions)} permission categories"

