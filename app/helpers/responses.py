# responses.py
from fastapi.responses import JSONResponse

# Common error responses
common_responses = {
    422: {"description": "Unprocessable Entity - Validation error."},
    500: {"description": "Internal Server Error - An unexpected error occurred."},
}

# Registration-specific responses
registration_responses = {
    400: {"description": "Bad Request - Invalid input data."},
    409: {"description": "Conflict - User already exists."},
    **common_responses,
}

# Authentication-specific responses (login routes)
auth_responses = {
    401: {"description": "Unauthorized - Invalid credentials."},
    403: {"description": "Forbidden - Access denied."},
    **common_responses,
}

#login responses
login_responses = {
    400: {"description": "Bad Request - Invalid input data."},
    401: {"description": "Unauthorized - Invalid credentials."},
    404: {"description": "Not Found - User not found."},
    **common_responses,
}

# Forgot password responses
forgot_password_responses = {
    400: {"description": "Bad Request - Invalid input data."},
    404: {"description": "Not Found - User not found."},
    **common_responses,
}

# Reset password responses
reset_password_responses = {
    400: {"description": "Bad Request - Invalid reset code."},
    404: {"description": "Not Found - User not found."},
    401: {"description": "Unauthorized - Usernot verified."},
    **common_responses,
}


def custom_http_exception(status_code: int, message: str):
    """
    Creates a custom error response in the format:
    {
        "status": "failed",
        "message": <message>,
        "data": {}
    }
    
    Args:
        status_code (int): The HTTP status code.
        message (str): The error message.

    Returns:
        JSONResponse: The formatted error response.
    """
    return JSONResponse(
        status_code=status_code,
        content={
            "status": "failed",
            "message": message,
            "data": {}
        }
    )
