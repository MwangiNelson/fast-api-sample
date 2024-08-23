from datetime import datetime
from decouple import config
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import Table, MetaData, Column, table, text
from sqlalchemy.future import select
import pandas as pd


DATABASE_URL = config("DATABASE_URL")
SECRET_KEY = config("SECRET_KEY", default='default_secret_key')
ALGORITHM = config("ALGORITHM", "HS256")
ACCESS_TOKEN_VALIDITY = config("ACCESS_TOKEN_VALIDITY", 30)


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

    async def new_session(self):
        """Create a new session."""
        print("new session")
        self.session = async_sessionmaker(
            self.engine, expire_on_commit=False, class_=AsyncSession)()
        return self.session

    async def create_all(self):
        """Create all tables."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def write_df(self, df: pd.DataFrame, table_name: str, append_time=True, column_types=None):
        """
        Write a DataFrame to the specified table.

        Parameters:
        - df (pd.DataFrame): DataFrame to be written to the database
        - table_name (str): Name of the table in the database
        - append_time (bool): If True, append current timestamp to the DataFrame
        - column_types (dict): Dictionary specifying column types for the table

        Returns:
        None
        """
        if append_time:
            df["creation_date"] = datetime.now()

        # set file ID
        if 'file_id' in df.columns:
            df["file_id"] = df["file_name"].apply(lambda x: hash(x))

        # Now use the async engine for executing queries
        async_engine = create_async_engine(DATABASE_URL)

        async def insert_data(df):
            try:
                async with async_engine.begin() as conn:
                    # Insert data
                    for index, row in df.iterrows():
                        # The below dictionary that represents a row
                        row_dict = row.to_dict()

                        # Replace NaN values with None
                        row_dict = {k: (v if pd.notna(v) else None)
                                    for k, v in row_dict.items()}
                        # Create an insert statement
                        insert_statement = text(
                            f"INSERT INTO {table_name} ({', '.join(row_dict.keys())}) VALUES ({', '.join(':' + key for key in row_dict.keys())})"
                        )

                        # Execute the insert statement
                        await conn.execute(insert_statement, row_dict)

                    # Commit the changes
                    await conn.commit()
            except Exception as e:
                print(f"An error occurred: {e}")

        # Call the function with the DataFrame you want to insert
        await insert_data(df)

    async def auto_add_new_columns_to_existing_table(self, table_name: str, new_columns: dict):
        """
        Auto add new columns to an existing table.

        Parameters:
        - table_name (str): Name of the table in the database
        - new_columns (dict): Dictionary specifying new columns and their types

        Returns:
        None
        """
        metadata = MetaData()
        table = Table(table_name, metadata,
                      autoload_with=self.engine.sync_engine)
        for column_name, column_type in new_columns.items():
            if column_name not in table.columns:
                column = Column(column_name, column_type)
                table.append_column(column)
        async with self.engine.begin() as conn:
            await conn.run_sync(metadata.create_all, self.engine)

    async def read_df_table(self, table_name: str) -> pd.DataFrame:
        """
        Read a table from the database and return it as a DataFrame.

        Parameters:
        - table_name (str): Name of the table in the database

        Returns:
        pd.DataFrame: DataFrame containing the data from the specified table
        """
        stmt = select('*').select_from(table(table_name))
        async with self.engine.begin() as conn:
            result = await conn.execute(stmt)
        return pd.DataFrame(result.all(), columns=result.keys())

    async def read_df_query(self, query: str) -> pd.DataFrame:
        """
        Read a query result from the database and return it as a DataFrame.

        Parameters:
        - query (str): SQL query to be executed

        Returns:
        pd.DataFrame: DataFrame containing the query result
        """
        async with self.engine.begin() as conn:
            result = await conn.execute(query)
        return pd.DataFrame(result.all(), columns=result.keys())

    async def truncate_table(self, table_name: str):
        """
        Truncate a table in the database.

        Parameters:
        - table_name (str): Name of the table in the database

        Returns:
        None
        """
        async with self.engine.begin() as conn:
            await conn.execute(f'TRUNCATE TABLE {table_name}')

    async def drop_table(self, table_name: str):
        """
        Drop a table from the database.

        Parameters:
        - table_name (str): Name of the table in the database

        Returns:
        None
        """
        async with self.engine.begin() as conn:
            await conn.execute(f'DROP TABLE {table_name}')

    async def get_all_table_names(self) -> list:
        """
        Get a list of all table names in the database.

        Returns:
        list: List of table names
        """
        async with self.engine.begin() as conn:
            return await conn.run_sync(self.engine.dialect.get_table_names)

    async def get_all_table_dicts(self) -> dict:
        """
        Get a dictionary of all table names and their corresponding DataFrames.

        Returns:
        dict: Dictionary with table names as keys and DataFrames as values
        """
        table_names = await self.get_all_table_names()
        return {table_name: await self.read_df_table(table_name) for table_name in table_names}


db = DatabaseSession()


async def commit_rollback():
    try:
        await db.commit()
    except Exception:
        await db.rollback()
        raise