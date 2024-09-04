# responses.py
from fastapi.responses import JSONResponse

# Common error responses
common_responses = {
    422: {
        "description": "Unprocessable Entity - Validation error. This occurs when required fields are missing, "
                       "data types are incorrect, or input data does not meet validation criteria.",
        "content": {
            "application/json": {
                "example": {
                    "detail": [
                        {
                            "type": "missing",
                            "loc": ["body", "lname"],
                            "msg": "Field required",
                            "input": {
                                "fname": "string",
                                "email": "string",
                                "password": "string"
                            }
                        }
                    ]
                }
            }
        }
    },
    500: {
        "description": "Internal Server Error - An unexpected error occurred on the server, often due to an unhandled exception or server misconfiguration.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "An unexpected error occurred during registration.",
                    "data": None
                }
            }
        }
    },
}

# Registration-specific responses
registration_responses = {
    400: {
        "description": "Bad Request - Invalid input data. This can occur when the email format is incorrect or when disposable emails are used.",
        "content": {
            "application/json": {
                "examples": {
                    "invalid_email_format": {
                        "summary": "Invalid Email Format",
                        "value": {
                            "status": "error",
                            "message": "Invalid email format",
                            "data": None
                        }
                    },
                    "disposable_email": {
                        "summary": "Disposable Email Not Allowed",
                        "value": {
                            "status": "error",
                            "message": "Disposable emails are not allowed",
                            "data": None
                        }
                    }
                }
            }
        }
    },
    409: {
        "description": "Conflict - This error occurs when trying to register with an email that already exists in the system.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Email already exists",
                    "data": None
                }
            }
        }
    },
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
