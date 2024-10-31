create_biling_response = {
    200: {
        "description": "Billing account created successfully",
        "content": {
            "application/json": {
                "example": {
                    "data": {
                        "id": 1,
                        "user_id": 1,
                        "created_at": "2021-09-30T14:17:00.000Z",
                        "updated_at": "2021-09-30T14:17:00.000Z"
                    },
                    "message": "Billing account created successfully"
                }
            }
        }
    },
    500: {
        "description": "An error occurred while creating the billing account.",
        "content": {
            "application/json": {
                "example": {
                    "detail": "An error occurred while creating the billing account."
                }
            }
        }
    }
}
