corporate_users_response = {
    200: {
        "description": "Successful Response",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "Corporate users fetched successfully.",
                    "data": {
                        "corporate_users": [
                            {
                                "id": 1,
                                "fname": "John",
                                "lname": "Doe",
                                "email": "john.doe@example.com",
                                "created_at": "2023-09-01T12:00:00",
                                "updated_at": "2023-09-15T08:30:00",
                                "verified": True,
                                "role": "CorporateUser",
                                "corporate_id": 1
                            },
                            {
                                "id": 2,
                                "fname": "Jane",
                                "lname": "Smith",
                                "email": "jane.smith@example.com",
                                "created_at": "2023-09-02T14:15:00",
                                "updated_at": "2023-09-16T09:45:00",
                                "verified": False,
                                "role": "CorporateUser",
                                "corporate_id": 1
                            }
                        ]
                    }
                }
            }
        }
    },
}
