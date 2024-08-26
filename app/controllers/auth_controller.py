from typing import Annotated
from datetime import datetime

from decouple import config
from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel
from ..schemas import RegisterRegularUser
from ..repositories.user_repositories import UserRepo

from app.models.user import User

SECRE_KEY = config('SECRET_KEY')
ALGORITHM = config('ALGORITHM', "HS256")
ACCESS_TOKEN_VALIDITY = config('ACCESS_TOKEN_VALIDITY', 30)

outh2_scheme = OAuth2PasswordBearer(tokenUrl="token")
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def register(request: RegisterRegularUser):
    """
    Register route to be used to create a new regular user:
    """
    user = User(
        fname=request.fname,
        lname=request.lname,
        email=request.email,
        password=request.password,
        
    )
    await UserRepo.create(user)


async def login(email: str, password: str):
    """
    Login route to be used to authenticate a user:
    """
    user = await UserRepo.get_by_email(email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    if not pwd_context.verify(password, user.password):
        raise HTTPException(status_code=400, detail="Incorrect password")
    return user