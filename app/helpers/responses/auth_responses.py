# responses.py
from fastapi.responses import JSONResponse

# Common error responses defined individually
unprocessable_entity_response = {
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
    }
}

internal_server_error_response = {
    500: {
        "description": "Internal Server Error - An unexpected error occurred on the server, often due to an unhandled exception or server misconfiguration.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "An unexpected error occurred.",
                    "data": None
                }
            }
        }
    }
}

not_found_response = {
    404: {
        "description": "Not Found - The requested resource was not found.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Resource not found.",
                    "data": None
                }
            }
        }
    }
}

# Combining common responses without duplication
common_responses = {**unprocessable_entity_response, **internal_server_error_response}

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

# Corporate registration responses
corporate_registration_responses = {
    201: {
        "description": "Created - Corporate registration completed successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "Corporate registration completed successfully",
                    "data": None
                }
            }
        }
    },
    **registration_responses,
}


#login responses
login_responses = {
    200: {
        "description": "Successful Login - Returns user token, role, corporate ID, and active subscriptions.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "Login successful",
                    "data": {
                        "token": "example.jwt.token",
                        "user_role": "RegularUser",
                        "corporate_id": None,
                        "subscriptions": [
                            {
                                "type": "free",
                                "start_date": "2024-09-05T07:23:32",
                                "end_date": "2034-09-03T07:23:32",
                                "status": "active"
                            }
                        ]
                    }
                }
            }
        }
    },
    400: {
        "description": "Bad Request - Invalid input data.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Bad Request - Invalid input data.",
                    "data": None
                }
            }
        }
    },
    401: {
        "description": "Unauthorized - Invalid credentials or unverified account.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "User account not verified.",
                    "data": None
                }
            }
        }
    },
    403: {
        "description": "Forbidden - User account is blocked.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "User account is blocked.",
                    "data": None
                }
            }
        }
    },
    **not_found_response,
    **common_responses,
}

# Forgot password responses
forgot_password_responses = {
    400: {"description": "Bad Request - Invalid input data."},
    401: {
        "description": "Unauthorized - The user's account is not verified.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "User account not verified.",
                    "data": None
                }
            }
        }
    },
    **not_found_response,
    **common_responses,
}

# Reset password responses
reset_password_responses = {
    400: {"description": "Bad Request - Invalid reset code."},
    404: {"description": "Not Found - User not found."},
    401: {"description": "Unauthorized - Usernot verified."},
    **common_responses,
}

update_password_responses = {
    400: {"description": "Bad Request - Invalid input data."},
        401: {
        "description": "Unauthorized - Invalid credentials or unverified account.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "User account not verified.",
                    "data": None
                }
            }
        }
    },
    404: {"description": "Not Found - User not found.",
            "content": {
                "application/json": {
                    "example": {
                        "status": "error",
                        "message": "User not found.",
                        "data": None
                    }
                }
            }
            },

    200 : {"description": "Password updated successfully.",
            "content": {
                "application/json": {
                    "example": {
                        "status": "success",
                        "message": "Password updated successfully.",
                        "data": None
                    }
                }
            }
            },
    **common_responses,
}