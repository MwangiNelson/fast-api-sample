"""
This module provides configuration settings for different subscription types.

It defines default values for subscription amounts, durations, and restrictions
based on the type of subscription. These configurations are used throughout
the application to manage and enforce subscription-specific rules and behaviors.
"""

from typing import Dict, Any, List
from ...schemas import SubscriptionTypeEnum

# Default amounts for each subscription type, used to set the pricing.
DEFAULT_AMOUNTS = {
    SubscriptionTypeEnum.FREE: 0,
    SubscriptionTypeEnum.BASIC: 10,
    SubscriptionTypeEnum.PREMIUM: 20,
    SubscriptionTypeEnum.CORPORATE_BASIC: 50,
    SubscriptionTypeEnum.CORPORATE_PREMIUM: 100,
    SubscriptionTypeEnum.PAY_AS_YOU_GO: 0,
    SubscriptionTypeEnum.CORPORATE_PAYG: 0,
}

# Default durations for each subscription type (in days), used to determine the subscription validity period.
DEFAULT_DURATIONS = {
    SubscriptionTypeEnum.FREE: 3650,  # Represents 'unlimited' access for 10 years.
    SubscriptionTypeEnum.BASIC: 30,   # 30 days for basic monthly subscriptions.
    SubscriptionTypeEnum.PREMIUM: 365,  # 365 days for premium yearly subscriptions.
    SubscriptionTypeEnum.CORPORATE_BASIC: 30,  # Corporate basic monthly subscription.
    SubscriptionTypeEnum.CORPORATE_PREMIUM: 365,
    SubscriptionTypeEnum.PAY_AS_YOU_GO: 3650,  # Represents 'unlimited' access for 10 years.
    SubscriptionTypeEnum.CORPORATE_PAYG: 3650, 
}


DEFAULT_PAGE_LIMITS = {
    SubscriptionTypeEnum.FREE: 2,
    SubscriptionTypeEnum.BASIC: 20,
    SubscriptionTypeEnum.PREMIUM: None,  # Unlimited access
    SubscriptionTypeEnum.CORPORATE_BASIC: 100,
    SubscriptionTypeEnum.CORPORATE_PREMIUM: None,  # Unlimited access
    SubscriptionTypeEnum.PAY_AS_YOU_GO: None,  # Unlimited access
    SubscriptionTypeEnum.CORPORATE_PAYG: None,
}

DEFAULT_REPORT_LIMITS = {
    SubscriptionTypeEnum.FREE: 5,
    SubscriptionTypeEnum.BASIC: 10,
    SubscriptionTypeEnum.PREMIUM: 50,
    SubscriptionTypeEnum.CORPORATE_BASIC: 100,
    SubscriptionTypeEnum.CORPORATE_PREMIUM: None,  # Unlimited
    SubscriptionTypeEnum.PAY_AS_YOU_GO: None,  # Unlimited
    SubscriptionTypeEnum.CORPORATE_PAYG: None,
}

DEFAULT_UPLOAD_FREQUENCIES = {
    SubscriptionTypeEnum.FREE: "monthly",
    SubscriptionTypeEnum.BASIC: "weekly",
    SubscriptionTypeEnum.PREMIUM: "daily",
    SubscriptionTypeEnum.CORPORATE_BASIC: "daily",
    SubscriptionTypeEnum.CORPORATE_PREMIUM: "unlimited",  # Unlimited uploads
    SubscriptionTypeEnum.PAY_AS_YOU_GO: "unlimited",  # Unlimited uploads
    SubscriptionTypeEnum.CORPORATE_PAYG: "unlimited",
}

DEFAULT_DESCRIPTIONS = {
    SubscriptionTypeEnum.FREE: "Free plan with basic access to limited features.",
    SubscriptionTypeEnum.BASIC: "Basic plan with more features and higher limits.",
    SubscriptionTypeEnum.PREMIUM: "Premium plan with full access to all features.",
    SubscriptionTypeEnum.CORPORATE_BASIC: "Corporate Basic plan with team access and moderate usage.",
    SubscriptionTypeEnum.CORPORATE_PREMIUM: "Corporate Premium plan with unlimited access for teams.",
    SubscriptionTypeEnum.PAY_AS_YOU_GO: "Pay-As-You-Go plan with unlimited access and usage deposeit funds to your wallet.",
    SubscriptionTypeEnum.CORPORATE_PAYG: "Corporate Pay-As-You-Go plan with unlimited access and usage for teams.",
}

DEFAULT_IS_RECURRING = {
    SubscriptionTypeEnum.FREE: False,
    SubscriptionTypeEnum.BASIC: True,
    SubscriptionTypeEnum.PREMIUM: True,
    SubscriptionTypeEnum.CORPORATE_BASIC: True,
    SubscriptionTypeEnum.CORPORATE_PREMIUM: True,
    SubscriptionTypeEnum.PAY_AS_YOU_GO: False,
    SubscriptionTypeEnum.CORPORATE_PAYG: False,
}


# features for each subscription type e,g Baic, Premium, Corporate
FEATURES = {
    SubscriptionTypeEnum.FREE: [
        "Limited access to basic features",
        "Monthly report summary",
        "Limited page analysis",
    ],
    SubscriptionTypeEnum.BASIC: [
        "Analysis of up to 200 pages per month",
        "Simple spending breakdown by category",
        "Email report of monthly analysis",
    ],
    SubscriptionTypeEnum.PREMIUM: [
        "Unlimited page analysis",
        "Advanced spending insights",
        "Customizable reports and dashboards",
    ],
    SubscriptionTypeEnum.CORPORATE_BASIC: [
        "Team access and collaboration",
        "Monthly spending reports",
        "Moderate page analysis",
    ],
    SubscriptionTypeEnum.CORPORATE_PREMIUM: [
        "Unlimited team access and collaboration",
        "Advanced analytics and insights",
        "Customizable corporate reports",
    ],
    SubscriptionTypeEnum.PAY_AS_YOU_GO: [
        "Unlimited access to all features",
        "Pay only for what you use",
        "No monthly commitment",
    ],
    SubscriptionTypeEnum.CORPORATE_PAYG: [
        "Unlimited team access and usage",
        "Pay only for what you use",
        "Team and account management",
        "No monthly commitment",
    ],
}



def get_default_amount(type_enum: SubscriptionTypeEnum) -> int:
    """
    Get the default amount based on the subscription type.

    Args:
        type_enum (SubscriptionTypeEnum): The subscription type.

    Returns:
        int: The default amount (price) associated with the subscription type.
    """
    return DEFAULT_AMOUNTS.get(type_enum, 0)

def get_default_duration(type_enum: SubscriptionTypeEnum) -> int:
    """
    Get the default duration based on the subscription type.

    Args:
        type_enum (SubscriptionTypeEnum): The subscription type.

    Returns:
        int: The duration in days for which the subscription is valid.
    """
    return DEFAULT_DURATIONS.get(type_enum, 3650)

def get_features(type_enum: SubscriptionTypeEnum) -> List[str]:
    """
    Get the features associated with a subscription type.

    Args:
        type_enum (SubscriptionTypeEnum): The subscription type.

    Returns:
        Dict[str, Any]: A dictionary of features for the given subscription type.
    """
    return FEATURES.get(type_enum, [])

def get_is_recurring(type_enum: SubscriptionTypeEnum) -> bool:
    """
    Get whether the subscription type is recurring.

    Args:
        type_enum (SubscriptionTypeEnum): The subscription type.

    Returns:
        bool: True if the subscription type is recurring, False otherwise.
    """
    return DEFAULT_IS_RECURRING.get(type_enum, False)


def get_page_limit(type_enum: SubscriptionTypeEnum) -> int:
    return DEFAULT_PAGE_LIMITS.get(type_enum)

def get_report_limit(type_enum: SubscriptionTypeEnum) -> int:
    return DEFAULT_REPORT_LIMITS.get(type_enum)

def get_upload_frequency(type_enum: SubscriptionTypeEnum) -> str:
    return DEFAULT_UPLOAD_FREQUENCIES.get(type_enum)

def get_description(type_enum: SubscriptionTypeEnum) -> str:
    return DEFAULT_DESCRIPTIONS.get(type_enum)

def calculate_frequency_and_unit(duration_in_days: int) -> dict:
    """
    Calculate the billing frequency and unit from duration_in_days.

    Args:
        duration_in_days (int): The duration in days for the subscription.

    Returns:
        dict: A dictionary containing `frequency` and `frequency_unit`.
    """
    if duration_in_days < 7:
        return {"frequency": duration_in_days, "frequency_unit": "D"}
    elif duration_in_days < 30:
        return {"frequency": duration_in_days // 7, "frequency_unit": "W"}
    elif duration_in_days < 365:
        return {"frequency": duration_in_days // 30, "frequency_unit": "M"}
    else:
        return {"frequency": duration_in_days // 365, "frequency_unit": "Y"}

