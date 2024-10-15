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
        "description": "Conflict - A KYC document of this type already exists and cannot be overwritten.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Identity Document has already been uploaded.",
                    "data": None
                }
            }
        }
    }
}
