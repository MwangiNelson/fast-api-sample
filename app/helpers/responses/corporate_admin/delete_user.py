not_found_response = {
    404: {
        "description": "Not Found - The user was not found.",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "User not found.",
                    "data": None
                }
            }
        }
    }
}