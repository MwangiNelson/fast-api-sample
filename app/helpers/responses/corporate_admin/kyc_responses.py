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
    400: {
        "description": "Bad Request - Unsupported file type.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Unsupported file type",
                    "data": None
                }
            }
        }
    },
    409: {
        "description": "Conflict - A KYC document of this type has already been uploaded.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "A KYC document of this type already exists.",
                    "data": None
                }
            }
        }
    }
}

kyc_replace_responses = {
    200: {
        "description": "OK - KYC document replaced successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "KYC document replaced successfully.",
                    "data": {
                        "id": 123,
                        "file_name": "example.pdf",
                        "status": "PENDING",
                        "updated_at": "2024-09-16T07:23:32"
                    }
                }
            }
        }
    },
    400: {
        "description": "Bad Request - Unsupported file type.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Unsupported file type",
                    "data": None
                }
            }
        }
    },
    409: {
        "description": "Conflict - This can occur when the same file is re-uploaded.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "The file 'example.pdf' already exists and cannot be re-uploaded.",
                    "data": None
                }
            }
        }
    },
    403: {
        "description": "Forbidden - You do not have permission to replace this document.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "You do not have permission to replace this document.",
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
    }
}
