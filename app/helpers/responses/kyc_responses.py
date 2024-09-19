unauthorized_response = {
    401: {
        "description": "Unauthorized - The user is not authenticated or lacks the necessary permissions.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Unauthorized access. Please log in to upload KYC documents.",
                    "data": None
                }
            }
        }
    }
}

forbidden_response = {
    403: {
        "description": "Forbidden - The request is understood, but it has been refused due to lack of permissions.",
        "content": {
            "application/json": {
                "examples": {
                    "Missing Token": {
                        "summary": "No token provided",
                        "value": {
                            "detail": "Not authenticated"
                        }
                    },
                    "Invalid or Expired Token": {
                        "summary": "Invalid or expired token",
                        "value": {
                            "detail": {
                                "status": "Forbidden",
                                "msg": "Invalid or expired token."
                            }
                        }
                    }
                }
            }
        }
    }
}

internal_server_error_response = {
    500: {
        "description": "Internal Server Error - An unexpected error occurred while processing the KYC document upload.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "An unexpected error occurred during KYC upload.",
                    "data": None
                }
            }
        }
    }
}

common_kyc_responses = {**unauthorized_response, **forbidden_response, **internal_server_error_response}

kyc_upload_responses = {
    201: {
        "description": "Created - KYC document uploaded successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "KYC document uploaded successfully.",
                    "data": {
                        "id": 123,
                        "file_name": "example.pdf",
                        "status": "PENDING",
                        "uploaded_at": "2024-09-16T07:23:32"
                    }
                }
            }
        }
    },
    **common_kyc_responses,
}
