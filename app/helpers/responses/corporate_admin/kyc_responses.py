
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
    }
    }
