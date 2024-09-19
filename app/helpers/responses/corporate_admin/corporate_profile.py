profile_response = {
200: {
            "description": "Successful Response",
            "content": {
                "application/json": {
                    "example": {
                        "status": "success",
                        "message": "Corporate profile fetched successfully.",
                        "data": {
                            "id": 1,
                            "company_name": "Tech Corp",
                            "company_address": "1234 Innovation Drive",
                            "industry": "Technology",
                            "verification_status": "approved",
                            "created_at": "2023-09-01T12:00:00",
                            "updated_at": "2023-09-15T08:30:00"
                        }
                    }
                }
            }
        }}