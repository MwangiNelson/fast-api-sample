# responses.py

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