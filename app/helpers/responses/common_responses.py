# app/helpers/responses/common_responses.py

common_responses = {
    401: {
        "description": "Unauthorized. The user is not authenticated.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Unauthorized access",
                    "data": None,
                }
            }
        },
    },
    403: {
        "description": "Forbidden. The user doesn't have the necessary permissions.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Permission denied",
                    "data": None,
                }
            }
        },
    },
    500: {
        "description": "Internal Server Error.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Internal server error",
                    "data": None,
                }
            }
        },
    },
}
