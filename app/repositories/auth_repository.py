from datetime import timedelta, datetime
from typing import Optional

from fastapi import HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import jwt

from app.config import ALGORITHM, SECRET_KEY, ACCESS_TOKEN_VALIDITY
from fastapi import Depends


class JWTRepository:
    """
    This class generates the bearer token and decodes it. 
    only if the token is valid and not expired, it will be decoded.
    only if the client credentials are valid, it will be generated.

    @refrence: https://fastapi.tiangolo.com/tutorial/security/oauth2-jwt/

    methods:
    - generate_token: generates the token
    - decode_token: decodes the token
    - extract_token: extracts the token from the request

    """


    def __init__(self, data=None, token: str = None):
        """
        initializes the class with the data and token
        args:
        - data: dict which contains the data to be encoded e.g. {"username": "admin"}
        - token: str which contains the token to be decoded e.g. "Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."

        """
        if data is None:
            data = {}
        self.data = data
        self.token = token


    def generate_token(self, expires_at: Optional[timedelta] = None):
        """
        method to generate the token
        takes the data and encodes it with the expiry time
    
        args:
        - expires_at: timedelta which contains the token expiry time e.g. timedelta(minutes=15)
        
        """

        # get the data to be encoded and create a copy of its
        to_encode = self.data.copy()

        # check if the expiry time is provided or not 
        # if not, set the expiry time to the value of ACCESS_TOKEN_VALIDITY in the config file
        if expires_at:
            expires_at = datetime.utcnow() + expires_at
        else:
            expires_at = datetime.utcnow() + timedelta(minutes=int(ACCESS_TOKEN_VALIDITY))

        to_encode.update({"exp": expires_at})

        # encode the data and return the token
        # using the secret key and algorithm from the config file
        return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

    def decode_token(self):
        """
        method to decode the token
        takes the token and decodes it with the expiry time
        if the token is expiredor invalid, it will return None
        datetime.time() is used to get the current time
        check if the expiry time is greater than the current time
        if not, return None
        """
        try:
            payload = jwt.decode(self.token, SECRET_KEY, algorithms=[ALGORITHM])

            return payload if payload['exp'] >= datetime.time() else None
        except:
            return {}

    @staticmethod
    def extract_token(token: str):
        """
        method to extract the token from the request
        takes the token and decodes it
        this will be used in the JWTBearer class to extract the token from the request
        """
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])


class JWTBearer(HTTPBearer):
    """
    class to extract the token from the request
    used as a dependency in the routes to extract the token from the request
    this ensures that the token is valid and not a fake one
    before executing the JWTRepositor class
    """
    def __init__(self, auto_error: bool = True):
        """
        initializes the class with the auto_error
        args:
        - auto_error: bool which contains the auto_error value as True or False
        returns:
        - the token if valid and not expired
        - else, returns an error
        """
        super(JWTBearer, self).__init__(auto_error=auto_error)

    async def __call__(self, request: Request):
        """
        method to extract the token from the request
        takes the request and extracts the token from it
        remember our target on the request is the Authorization header

        args:
        - request: the request object
        returns:
        - the token if valid and not expired
        """
        credentials: HTTPAuthorizationCredentials = await super(JWTBearer, self).__call__(request)

        if credentials:
            if not credentials.scheme == 'Bearer':
                raise HTTPException(
                    status_code=403,
                    detail={'status': 'Forbidden', 'msg': 'Invalid authentication schema.'}
                )
            if not self.verify_jwt(credentials.credentials):
                raise HTTPException(
                    status_code=403,
                    detail={'status': 'Forbidden', 'msg': 'Invalid or expired token.'}
                )

            return credentials.credentials

        raise HTTPException(
            status_code=403,
            detail={'status': 'Forbidden', 'msg': 'Invalid authorization code.'}
        )

    @staticmethod
    def verify_jwt(token: str):
        """
        method to decode the token
        args:
        -token to decode
        returns:
        - the token if valid and not expired
        - else, returns None
        """

        try:
            return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM]) is not None
        except:
            return None
        
    @staticmethod
    def verify_jwt(token: str):
        try:
            return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM]) is not None
        except:
            return None

async def admin_role_required(token: str = Depends(JWTBearer())):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_role = payload.get("user_role")
        print(f"User role: {user_role}")
        if user_role == "Admin":
            return True
        raise HTTPException(status_code=403, detail="Admin privileges required")
    except jwt.JWTError:
        raise HTTPException(status_code=403, detail="Invalid token or insufficient permissions")