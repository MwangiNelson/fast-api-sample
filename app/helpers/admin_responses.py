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
delete_corporate_response = {
    403: {
        "description": "Forbidden - Admin privileges required.",
        "content": {
            "application/json": {
                "example": {
                    "status": "forbidden",
                    "message": "Admin privileges required.",
                    "data": None
                }
            }
        }
    },
    404: {
        "description": "Not Found - The requested corporate was not found.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Corporate with id :corporate_id not found.",
                    "data": None
                }
            }
        }
    },
    200: {
        "description": "Corporate deleted successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "Corporate deleted successfully.",
                    "data": None
                }
            }
        }
    },
    **common_responses

}

get_all_users_response = {
    403: {
        "description": "Forbidden - Admin privileges required.",
        "content": {
            "application/json": {
                "example": {
                    "status": "forbidden",
                    "message": "Admin privileges required.",
                    "data": None
                }
            }
        }
    },
    200: {
        "description": "All users fetched successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "All users fetched successfully.",
                    "data": {
                        "users": [
                            {
                                "id": 1,
                                "fname": "John",
                                "lname": "Doe",
                                "email": "t=johndoe@gmail.com",
                                "role": "RegularUser",
                                "created_at": "2024-09-13T05:25:00",
                                "updated_at": "2024-09-13T05:25:00",
                                "verified": "false",
                                "subscription_type": "free",
                                "corporate": "Red Ventures"
                            }
                        ]
                    }
                }
            }
        }
    },
    **common_responses
}


dowload_kyc_document_response = {
    403: {
        "description": "Forbidden - Admin privileges required.",
        "content": {
            "application/json": {
                "example": {
                    "status": "forbidden",
                    "message": "Admin privileges required.",
                    "data": None
                }
            }
        }
    },
    404: {
        "description": "Not Found - The requested KYC document was not found.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "KYC document with id 123456 not found.",
                    "data": None
                }
            }
        }
    },
    200: {
        "description": "KYC document downloaded successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "KYC document downloaded successfully.",
                    "data": {
                        "file_path": "https://example.com/kyc_document_1.pdf"
                    }
                }
            }
        }
    },
    **common_responses
}

get_corporate_kyc_documents_response = {
    403: {
        "description": "Forbidden - Admin privileges required.",
        "content": {
            "application/json": {
                "example": {
                    "status": "forbidden",
                    "message": "Admin privileges required.",
                    "data": None
                }
            }
        }
    },
    404: {
        "description": "Not Found - The requested corporate was not found.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Corporate with id 123456 not found.",
                    "data": None
                }
            }
            },
    200: {
        "description": "All KYC documents fetched successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",

                    "message": "All KYC documents fetched successfully.",
                    "data": {
                        "kyc_documents": [
                            {
                                "id": 1,
                                "file_path": "https://example.com/kyc_document_1.pdf",
                                "uploaded_at": "2024-09-13T05:25:00"
                            }
                        ]
                    }
                }
            }
        }
    },
    **common_responses
}
}

kyc_document_status_update_response = {
    200: {
        "description": "KYC document status updated successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "KYC document status updated successfully.",
                    "data": None
                }
            }
        }
    }
}



kyc_delete_responses = {
    200: {
        "description": "OK - KYC document deleted successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "KYC document deleted successfully.",
                    "data": None
                }
            }
        }
    },
    404: {
        "description": "Not Found - The specified KYC document was not found.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "KYC document not found.",
                    "data": None
                }
            }
        }
    },
    403: {
        "description": "Forbidden - You do not have permission to delete this document.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "You do not have permission to delete this document.",
                    "data": None
                }
            }
        }
    },
    500: {
        "description": "Internal Server Error - An unexpected error occurred.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "An unexpected error occurred while deleting the KYC document.",
                    "data": None
                }
            }
        }
    }
}


update_user_response = {
    403: {
        "description": "Forbidden - Admin privileges required.",
        "content": {
            "application/json": {
                "example": {
                    "status": "forbidden",
                    "message": "Admin privileges required.",
                    "data": None
                }
            }
        }
    },
    404: {
        "description": "Not Found - The requested user was not found.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "User with id 123456 not found.",
                    "data": None
                }
            }
        }
    },
    200: {
        "description": "User updated successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "User updated successfully.",
                    "data": None
                }
            }
        }
    },
    **common_responses
}

block_user_response = {
    200: {
        "description": "User blocked successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "User blocked successfully.",
                    "data": {
                        "user_id": 1,
                        "email": "user@example.com",
                        "is_blocked": True
                    }
                }
            }
        }
    },
    **common_responses
}

unblock_user_response = {	
    200: {
        "description": "User unblocked successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "User unblocked successfully.",
                    "data": {
                        "user_id": 1,
                        "email": "user@example.com",
                        "is_blocked": False
                    }
                }
            }
        }
    },  
    **common_responses
}