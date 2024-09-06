# logging_config.py
import logging
import logging.config
from logging.handlers import RotatingFileHandler

# Define the logging configuration with correct formatter names
LOGGING_CONFIG = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "default": {
            "format": "%(asctime)s | %(levelname)-8s | %(name)s | %(filename)s:%(lineno)d | %(message)s",
        },
        "detailed": {
            "format": "%(asctime)s | %(levelname)-8s | %(name)s | %(filename)s:%(lineno)d | Function: %(funcName)s() | %(message)s",
        },
        "json": {
            "format": '{"time": "%(asctime)s", "level": "%(levelname)s", "name": "%(name)s", "message": "%(message)s"}',
        },
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "detailed",
            "level": "DEBUG",  # DEBUG for development, INFO for production
        },
        "file": {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": "app.log",
            "formatter": "json",  # Use the JSON formatter for file logs
            "level": "INFO",  # Start logging from INFO level in file
            "maxBytes": 10485760,  # 10MB per log file
            "backupCount": 5,      # Keep up to 5 backup files
        },
    },
    "loggers": {
        "sqlalchemy.engine": {
            "level": "WARNING",  # Set SQLAlchemy to WARNING level to reduce noise
            "handlers": ["console", "file"],
            "propagate": False,
        },
      },
    "root": {
        # "handlers": ["console", "file"],
        "handlers": ["console"],
        "level": "DEBUG",  # DEBUG for development, INFO in production
    },
}

# Apply the logging configuration
logging.config.dictConfig(LOGGING_CONFIG)

def get_logger(name: str):
    """
    Helper function to get a logger with the configured settings.
    
    Args:
        name (str): The name of the logger, usually __name__ from the calling module.
    
    Returns:
        Logger object with the specified name.
    """
    return logging.getLogger(name)
