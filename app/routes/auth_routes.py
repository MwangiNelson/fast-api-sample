from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status, Response


from ..helpers.responses import registration_responses, custom_http_exception
from ..controllers.auth_controller import register_regular_user, login_user
from ..schemas import RegisterUser, RegisterResponseSchema, LoginResponseSchema, LoginSchema, ResponseSchema
from ..helpers import ApiResponse

router = APIRouter(prefix='/auth', tags=['auth'])

@router.post(
    '/register', 
    response_model=RegisterResponseSchema,
    responses=registration_responses
)
async def register(user: Annotated[RegisterUser, Depends()], response: Response):
    """
    Register route to create a new regular user.
    This route uses the register_regular_user function from the auth controller to handle user registration.
    
    Args:
        user: RegisterUser - A validated user schema from the request body.

    Returns:
        RegisterResponseSchema: The details of the registered user.
    """
    try:
        data = await register_regular_user(user)
        data = data.dict()
        return ApiResponse.create_response(
            data=data, 
            message="User registration successful", 
            status="success", 
            status_code=201
        )
    except HTTPException as e:
        response.status_code = e.status_code
        return ApiResponse.create_response(
            message=e.detail, 
            status="error", 
            status_code=e.status_code, 
            data=None
        )
    except Exception as e:
        response.status_code = 500
        return ApiResponse.create_response(
            message="An unexpected error occurred during registration.", 
            status="error", 
            status_code=500, 
            data=None
        )

@router.post('/login', response_model=ResponseSchema, status_code=status.HTTP_200_OK)
async def login(user: Annotated[LoginSchema, Depends()], response: Response):
    """
    Login route to authenticate a user.
    This route uses the login_user function from the auth controller to handle user login.

    Args:
        user: LoginSchema - A validated user schema from the request body.
        response: Response - The response object to set the status code dynamically.

    Returns:
        ResponseSchema: The details of the authenticated user or an error message.
    """
    try:
        data = await login_user(user)
        #update data to a dictionary
        data = data.dict()
        return ApiResponse.create_response(data=data, message="Login successful", status="success", status_code=200)
    except HTTPException as e:
        response.status_code = e.status_code  # Correct way to set the status code
        print(f"An HTTPException occurred on router level: {e}")
        return ApiResponse.create_response(message=e.detail, status="error", status_code=e.status_code, data=None)
    except Exception as e:
        response.status_code = 500  # Correct way to set the status code
        print(f"An unexpected error occurred on router level: {e}")
        return ApiResponse.create_response(message="An unexpected error occurred during login.", status="error", status_code=500, data=None)
