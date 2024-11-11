from typing import Optional

from sqlalchemy import select
from app.config import db, commit_rollback
from app.models.billing_detail import BillingDetails
from app.models.role import Role
from .base_repository import BaseRepo
from app.utils.error_handlers import db_error_handler
from fastapi import HTTPException
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from datetime import datetime, timezone


class BillingRepo(BaseRepo):
    """
    This class contains methods for CRUD operations on the billing_details table.
    Since we are inheriting from BaseRepo lots of methods are already implemented.
    Thus we only need to implement the methods that are unique to this class.
    """
    
    model = BillingDetails
