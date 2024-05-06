from decouple import config
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

DATABASE_URL = config("DATABASE_URL")
SECRET_KEY = config("SECRET_KEY")
ALGORITHM = config("ALGORITHM", "HS256")
ACCESS_TOKEN_VALIDITY = config("ACCESS_TOKEN_VALIDITY", 30)


class Base(DeclarativeBase):
    pass


class DatabaseSession:
    def __init__(self):
        self.session = None
        self.engine = None

    def __getattr__(self, item):
        return getattr(self.session, item)

    async def init(self):
        self.engine = create_async_engine(DATABASE_URL, future=True, echo=True)
        self.session = async_sessionmaker(
            self.engine, expire_on_commit=False, class_=AsyncSession)()

    async def create_all(self):
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)


db = DatabaseSession()


async def commit_rollback():
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise