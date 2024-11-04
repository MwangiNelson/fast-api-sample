# Successful payment initiation response
subscription_payment_success_response = {
    200: {
        "description": "Successful Payment Initiation",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "Payment initiated successfully.",
                    "data": {
                        "payment_data": {
                            "url": "https://payment-gateway.com/checkout"
                        }
                    }
                }
            }
        }
    }
}

# Subscription not found error
subscription_not_found_response = {
    404: {
        "description": "Subscription Type Not Found",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Subscription type not found.",
                    "data": None
                }
            }
        }
    }
}

# Forbidden access - Corporate users without admin privileges cannot subscribe
forbidden_access_response = {
    403: {
        "description": "Forbidden Access",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Only corporate admins can subscribe to corporate plans.",
                    "data": None
                }
            }
        }
    }
}

# Bad request - Corporate admin cannot subscribe to individual plans
corporate_admin_individual_plan_response = {
    400: {
        "description": "Corporate Admins Cannot Subscribe to Individual Plans",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Corporate admins cannot subscribe to individual plans.",
                    "data": None
                }
            }
        }
    }
}

# Individual users cannot subscribe to corporate plans
individual_user_corporate_plan_response = {
    400: {
        "description": "Individual Users Cannot Subscribe to Corporate Plans",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Individual users cannot subscribe to corporate plans.",
                    "data": None
                }
            }
        }
    }
}

# PAYG subscriptions are not supported in this endpoint
payg_not_supported_response = {
    400: {
        "description": "PAYG Subscription Not Supported",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "PAYG subscription not supported here.",
                    "data": None
                }
            }
        }
    }
}

# Payment initiation error - issues with the IntaSend service
payment_initiation_error_response = {
    500: {
        "description": "Payment Initiation Failed",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Failed to initiate payment.",
                    "data": None
                }
            }
        }
    }
}

# Unexpected server error during payment initiation
unexpected_server_error_response = {
    500: {
        "description": "Unexpected Server Error",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "An error occurred while creating subscription payment.",
                    "data": None
                }
            }
        }
    }
}
