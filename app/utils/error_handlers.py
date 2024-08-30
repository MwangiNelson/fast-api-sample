import logging
from sqlalchemy.exc import SQLAlchemyError
from functools import wraps

# Initialize logger
logger = logging.getLogger(__name__)

def db_error_handler(func):
    """
    A decorator for handling database errors in repository methods.
    Catches SQLAlchemy errors, logs them, and raises a user-friendly exception.
    """
    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except SQLAlchemyError as e:
            logger.error(f"Database error in {func.__name__}: {e}")
            raise Exception("A database error occurred. Please try again later.")
        except Exception as e:
            logger.error(f"Unexpected error in {func.__name__}: {e}")
            raise Exception("An unexpected error occurred. Please try again later.")
    return wrapper
