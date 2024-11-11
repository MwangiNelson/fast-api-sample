from datetime import timedelta, datetime
from typing import List, Optional
from functools import wraps

from fastapi import HTTPException, Request, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import jwt

from app.config import ALGORITHM, SECRET_KEY, ACCESS_TOKEN_VALIDITY, REFRESH_TOKEN_VALIDITY
from app.helpers.logging_config import get_logger
from app.repositories.user_repository import UserRepo
from app.schemas import TokenDataSchema, UserRole

logger = get_logger(__name__)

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
    

    def generate_refresh_token(self, user_id: int) -> str:
        """
        Generates and saves a refresh token in the database.
        """
        refresh_data = {"user_id": user_id, "token_type": "refresh"}
        refresh_data["exp"] = datetime.utcnow() + timedelta(days=2)
        refresh_token = jwt.encode(refresh_data, SECRET_KEY, algorithm=ALGORITHM)

        # Save refresh token to the database (or update existing)
        return refresh_token
    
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

            if payload.get('exp', 0) < datetime.utcnow().timestamp():
                return {}
            
            return payload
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
        
async def get_current_user(token: str = Depends(JWTBearer())) -> TokenDataSchema:
    """
    Extracts and decodes the token, fetches the current authenticated user, and 
    retrieves the user's role permissions.

    Args:
        token: JWT token extracted by JWTBearer.

    Returns:
        TokenDataSchema: The authenticated user object with their permissions details.
    """
    try:
        # Decode the token using JWTRepository
        jwt_repo = JWTRepository(token=token)
        token_data = jwt_repo.decode_token()

        # Ensure the decoded data is valid
        if not isinstance(token_data, dict):
            logger.error("Decoded token data is not a valid dictionary.")
            raise HTTPException(status_code=400, detail="Invalid token data structure.")

        # Fetches the user's permissions from their role using the role_name in the token
        role_permissions = await UserRepo.get_user_permissions_by_role(token_data['user_role'])
        # Return the user data along with the role permissions
        return TokenDataSchema(
            email=token_data['email'],
            user_id=token_data['user_id'],
            corporate_id=token_data.get('corporate_id'),
            role_name=token_data['user_role'],
            permissions=role_permissions
        )
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Error fetching current user: {e}")
        raise HTTPException(status_code=401, detail="Could not validate credentials.")

# Decorator for Corporate Admins with specific permissions check
def corporate_admin_permission_required(category: str, required_permission: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user: TokenDataSchema = Depends(get_current_user), **kwargs):
            # Ensure the user is a Corporate Admin
            if current_user.role_name != UserRole.CORPORATE_ADMIN.value:
                raise HTTPException(status_code=403, detail="Only Corporate Admins can access this resource.")

            # Check if the permission category exists in the user's permissions
            if category not in current_user.permissions:
                logger.error(f"Permission category '{category}' not found in user permissions.")
                raise HTTPException(status_code=403, detail=f"Permission category '{category}' not found.")

            # Check if the user has the necessary permission in that category
            if required_permission not in current_user.permissions[category]:
                logger.error(f"Permission denied for '{required_permission}' in category '{category}'.")
                raise HTTPException(status_code=403, detail="Permission denied.")

            # Call the decorated function if all checks pass
            return await func(*args, current_user=current_user, **kwargs)

        return wrapper
    return decorator

# Decorator for Admins with full permissions check
def admin_permission_required(category: str, required_permission: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user: TokenDataSchema = Depends(get_current_user), **kwargs):
            # Ensures the user is an Admin
            if current_user.role_name != UserRole.ADMIN.value:
                raise HTTPException(status_code=403, detail="Admin role required.")

            # Checks if the permission category exists in the user's permissions
            if category not in current_user.permissions:
                logger.error(f"Permission category '{category}' not found in user permissions.")
                raise HTTPException(status_code=403, detail=f"Permission category '{category}' not found.")

            # Check if the user has the necessary permission in that category
            if required_permission not in current_user.permissions[category]:
                logger.error(f"Permission denied for '{required_permission}' in category '{category}'.")
                raise HTTPException(status_code=403, detail="Permission denied.")

            # Call the decorated function if all checks pass
            return await func(*args, current_user=current_user, **kwargs)

        return wrapper
    return decorator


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


def role_permission_required(allowed_roles: List[str], category: str, required_permission: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, current_user: TokenDataSchema = Depends(get_current_user), **kwargs):
            # Check if the user's role is in the allowed roles
            if current_user.role_name not in allowed_roles:
                raise HTTPException(status_code=403, detail="Access denied for your role.")

            # Check if the permission category exists in the user's permissions
            if category not in current_user.permissions:
                logger.error(f"Permission category '{category}' not found in user permissions.")
                raise HTTPException(status_code=403, detail=f"Permission category '{category}' not found.")

            # Check if the user has the necessary permission in that category
            if required_permission not in current_user.permissions[category]:
                logger.error(f"Permission denied for '{required_permission}' in category '{category}'.")
                raise HTTPException(status_code=403, detail="Permission denied.")

            # Call the decorated function if all checks pass
            return await func(*args, current_user=current_user, **kwargs)

        return wrapper
    return decorator


#function to take in refresh token and return a new access token

def refresh_token(token: str):
    """
    function to taken in refesf token as a parameter and return a new access token
   args:
    - token: str which contains the refresh token
    returns:
    - new access token
    - error: expired token if the token is expired
    - error: invalid token if the token is invalid
    """

    try:
        #decode the token
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        #check if the token is expired
        if payload.get('type') != 'refresh':
            raise HTTPException(status_code=400, detail="Invalid token type")
        if payload.get('exp', 0) < datetime.utcnow().timestamp():
            raise HTTPException(status_code=400, detail="Expired token")
        #generate a new access token
        new_token = JWTRepository(data={"email": payload.get('email'), "user_id": payload.get('user_id'), "user_role": payload.get('user_role')}).generate_token()
        return new_token
    except jwt.JWTError:    
        raise HTTPException(status_code=400, detail="Invalid token")
    except Exception as e:
        logger.error(f"Error refreshing token: {e}")
        raise HTTPException(status_code=400, detail="Error refreshing token")

