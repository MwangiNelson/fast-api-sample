# Successful wallet deposit initiation response
wallet_deposit_success_response = {
    200: {
        "description": "Wallet deposit initiated successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "Wallet deposit initiated successfully.",
                    "data": {
                        "payment_url": "https://payment-gateway.com/checkout"
                    }
                }
            }
        }
    }
}

# Invalid amount error for deposits
wallet_deposit_invalid_amount_response = {
    400: {
        "description": "Invalid Deposit Amount",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Invalid deposit amount. Amount must be positive.",
                    "data": None
                }
            }
        }
    }
}


# Unexpected error during wallet deposit initiation
wallet_deposit_unexpected_error_response = {
    500: {
        "description": "Unexpected Server Error",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "An error occurred while initiating wallet deposit.",
                    "data": None
                }
            }
        }
    }
}


# wallet balance response
wallet_balance_response = {
    200: {
        "description": "Wallet balance fetched successfully.",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "Wallet balance fetched successfully.",
                    "data": {
                        "balance": 1000
                    }
                }
            }
        }
    }
}

