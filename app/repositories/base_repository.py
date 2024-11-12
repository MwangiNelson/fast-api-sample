from http.client import HTTPException
from typing import Generic, Optional, TypeVar, Union, List

from sqlalchemy import select, update, delete

from app.config import db, commit_rollback
from app.utils.error_handlers import db_error_handler

T = TypeVar('T')


class BaseRepo:
    """
    This module defines a base repository class for performing CRUD operations on the database.
    all the other repositories will inherit from this class.

    Attributes:
        model: the model class to be used by the repository
    Methods:
        create: creates a new record in the database
        get_all: fetches all records from the database
        get_by_id: fetches a single record from the database
        update: updates a record in the database
        delete: deletes a record from the database


    """
    model = Generic[T]


    # model: Type[T]

    @classmethod
    @db_error_handler
    async def create(cls, instance: T = None, **kwargs) -> T:
        if instance:
            model = instance
        else:
            model = cls.model(**kwargs)

        db.add(model)
        await commit_rollback()
        await db.refresh(model)
        return model

    @classmethod
    @db_error_handler
    async def get_all(cls):
        """
        method to fetch all records from the database
        args:
            cls: the class to be used
        returns:
            a list of all the records in the database
        
        @classmethod:
            decorator to indicate that the method is a class method
            thus, it can be called on the class itself
        
        """
        qry = select(cls.model)

        return (await db.execute(qry)).scalars().all()

    @classmethod
    @db_error_handler
    async def get_by_id(cls, id: int) -> Optional[T]:
        """
        method to fetch a single record from the database by id
        args:
            id: the id of the record to be fetched
            cls: the class to be used
        returns:
            the record with the specified id
        """
        qry = select(cls.model).where(cls.model.id == id)

        return (await db.execute(qry)).scalars().one_or_none()

    @classmethod
    @db_error_handler
    async def update(cls, id: int, **kwargs) -> T:
        """
        method to update a record in the database
        args:
            id: the id of the record to be updated
            kwargs: the fields and values to be updated
            cls: the class to be used
        returns:
            the updated record model based on the id
        """
        qry = update(cls.model).where(cls.model.id == id).values(**kwargs).execution_options(
            synchronize_session='fetch')

        await db.execute(qry)
        await commit_rollback()

        #return the updated record
        return await cls.get_by_id(id)



    @classmethod
    @db_error_handler
    async def delete(cls, id: int):
        """
        method to delete a record from the database
        args:
            id: the id of the record to be deleted
            cls: the class to be used
        returns:
            None
        """
        qry = delete(cls.model).where(cls.model.id == id)

        await db.execute(qry)
        await commit_rollback()
    

    @classmethod
    @db_error_handler
    async def get_by_user_id(cls, user_id: int, single: bool = False) -> Union[T, None, List[T]]:
        """
        Fetches records from the table by user ID, with an option to return a single record or a list.

        Args:
            user_id (int): The ID of the user whose records are to be fetched.
            single (bool): Whether to return only a single record. Defaults to False.

        Returns:
            Union[T, None, List[T]]: Either a single object, a list of objects, or None if no record is found.
        """
        query = select(cls.model).where(cls.model.user_id == user_id)
        result = await db.execute(query)
        
        if single:
            return result.scalars().first()  # Returns the first matching record or None
        return result.scalars().all()  # Returns a list of all matching records
