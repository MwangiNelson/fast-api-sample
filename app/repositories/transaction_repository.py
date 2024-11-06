from typing import Optional
from app.config import db
from app.repositories.base_repository import BaseRepo
from app.models.transaction import Transaction, TransactionStatus
from app.utils.error_handlers import db_error_handler

class TransactionRepo(BaseRepo):
    model = Transaction
