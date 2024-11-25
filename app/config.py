from decouple import config
from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
import logging

logger = logging.getLogger(__name__)


DATABASE_URL = config("DATABASE_URL")
SECRET_KEY = config("SECRET_KEY", default='default_secret_key')
ALGORITHM = config("ALGORITHM", "HS256")
ACCESS_TOKEN_VALIDITY = config("ACCESS_TOKEN_VALIDITY", 30)
REFRESH_TOKEN_VALIDITY = config("REFRESH_TOKEN_VALIDITY", 30)


class Base(DeclarativeBase):
    pass


class DatabaseSession:
    def __init__(self):
        """Initialize the DatabaseSession."""
        self.session = None
        self.engine = None

    def __getattr__(self, item):
        return getattr(self.session, item)

    async def init(self):
        """Initialize the database connection."""
        self.engine = create_async_engine(DATABASE_URL, future=True, echo=True)
        self.session = async_sessionmaker(
            self.engine, expire_on_commit=False, class_=AsyncSession)()

    async def create_all(self):
        """Create all tables."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def new_session(self):
        """Create a new independent session."""
        # Creates a new session instance without altering the main session
        session = async_sessionmaker(
            self.engine, expire_on_commit=False, class_=AsyncSession
        )()
        return session
    

db = DatabaseSession()


async def commit_rollback():
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise
