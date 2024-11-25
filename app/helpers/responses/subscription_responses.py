combined_success_response = {
    200: {
        "description": "Successful Payment Initiation or Free Subscription Activation",
        "content": {
            "application/json": {
                "examples": {
                    "payment_initiation": {
                        "summary": "Payment Initiation Successful",
                        "value": {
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
    }
}

# Missing or invalid billing information error response
billing_info_missing_response = {
    400: {
        "description": "Billing Information Missing or Invalid",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "Billing information is missing or invalid.",
                    "data": None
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

# Non-recurring subscriptions are not supported in this endpoint
non_recurring_not_supported_response = {
    400: {
        "description": "PAYG Subscription Requires Wallet Deposit",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "PAYG subscription requires wallet deposit and is not processed directly through this endpoint.",
                    "data": None
                }
            }
        }
    }
}

# Non-recurring initiation error - issues with the IntaSend service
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

#c conflict response
sub_conflict_response = {
    409: {
        "description": "Duplicate Subscription Activation",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "You already have an active subscription of this type.",
                    "data": None
                }
            }
        }
    }
}

unsubscribe_success_response = {
    200: {
        "description": "Subscription Successfully Cancelled",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "Subscription cancelled successfully.",
                    "data": {
                        "message": "Subscription cancelled successfully",
                        "subscription_details": {
                            "id": 123,
                            "type": "Premium Plan",
                            "status": "CANCELLED",
                            "end_date": "2024-03-21T10:00:00Z",
                            "intasend_details": {
                                "subscription_id": "MRLD7QG",
                                "customer": {
                                    "customer_id": "7PQW9QL",
                                    "email": "user@example.com",
                                    "first_name": "John",
                                    "last_name": "Doe",
                                    "reference": "CUST_123"
                                },
                                "plan": {
                                    "name": "Premium Plan",
                                    "plan_id": "9NR58RJ",
                                    "frequency": 1,
                                    "frequency_unit": "M",
                                    "billing_cycles": 11,
                                    "currency": "KES",
                                    "amount": "1000.00"
                                },
                                "status": "CANCELED",
                                "completed_cycles": 1,
                                "updated_at": "2024-03-21T10:00:00Z"
                            }
                        }
                    }
                }
            }
        }
    }
}

no_active_subscription_response = {
    404: {
        "description": "No Active Subscription Found",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "No active subscription found for this user.",
                    "data": None
                }
            }
        }
    }
}

#succes for active subscriptions
subscription_response = {
    200: {
        "description": "Active Subscriptions Found",
        "content": {
            "application/json": {
                "example": {
                    "status": "success",
                    "message": "All active subscriptions fetched successfully.",
                    "data": {
                        "subscriptions": [
                            {
                                "id": 1,
                                "subscription_type_id": 1,
                                "user_id": 1,
                                "start_date": "2021-09-01",
                                "end_date": "2021-10-01",
                                "status": "active"
                            }
                        ]
                    }
                }
            }
        }
    }
}


subscription_cancellation_error_responses = {
    400: {
        "description": "Invalid Subscription Cancellation Request",
        "content": {
            "application/json": {
                "examples": {
                    "inactive_subscription": {
                        "summary": "Subscription Not Active",
                        "value": {
                            "status": "error",
                            "message": "Only active subscriptions can be cancelled",
                            "data": None
                        }
                    },
                    "missing_intasend_id": {
                        "summary": "Missing IntaSend Subscription ID",
                        "value": {
                            "status": "error",
                            "message": "IntaSend subscription ID not found for this recurring subscription",
                            "data": None
                        }
                    }
                }
            }
        }
    }
}


#500 for get active subscriptions
subscription_internal_server_error_response = {
    500: {
        "description": "Internal Server Error",
        "content": {
            "application/json": {
                "example": {
                    "status": "error",
                    "message": "An error occurred while fetching active subscriptions.",
                    "data": None
                }
            }
        }
    }
}