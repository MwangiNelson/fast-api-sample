payment_methods_response = {
    200: {
        "description": "Successful Response",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "Payment methods fetched successfully.",
                    "data": [
                        {
                            "id": 1,
                            "method_name": "visa",
                            "payment_details": "**** **** **** 1234",
                            "status": "active",
                            "address": "1234 Payment Ave",
                            "created_at": "2024-09-01T10:00:00",
                            "updated_at": "2024-09-05T12:00:00"
                        },
                        {
                            "id": 2,
                            "method_name": "mpesa",
                            "payment_details": "**** **** **** 5678",
                            "status": "active",
                            "address": "5678 Transfer St",
                            "created_at": "2024-09-02T11:00:00",
                            "updated_at": "2024-09-06T13:00:00"
                        }
                    ]
                }
            }
        }
    }
}


payment_method_creation_response = {
    200: {
        "description": "Successful Response",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "Payment method added successfully.",
                    "data": {
                        "id": 1,
                        "method_name": "visa",
                        "status": "active",
                        "created_at": "2024-09-01T10:00:00"
                    }
                }
            }
        }
    }
}

payment_method_deletion_response = {
    200: {
        "description": "Successful Response",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "Payment method deleted successfully.",
                    "data": None
                }
            }
        }
    }
}

payment_method_not_found_response = {
    404: {
        "description": "Not Found",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Payment method not found.",
                    "data": None
                }
            }
        }
    }
}


payment_method_update_response = {
    200: {
        "description": "Successful Response",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "Payment method updated successfully.",
                    "data": {
                        "id": 2,
                        "method_name": "visa",
                        "status": "active",
                        "created_at": "2024-09-19T20:55:43",
                        "updated_at": "2024-09-19T20:55:43"
                    }
                }
            }
        }
    }
}
