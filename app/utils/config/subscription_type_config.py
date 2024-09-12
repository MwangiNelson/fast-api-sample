"""
This module provides configuration settings for different subscription types.

It defines default values for subscription amounts, durations, and restrictions
based on the type of subscription. These configurations are used throughout
the application to manage and enforce subscription-specific rules and behaviors.
"""

from typing import Dict, Any
from ...schemas import SubscriptionTypeEnum

# Default amounts for each subscription type, used to set the pricing.
DEFAULT_AMOUNTS = {
    SubscriptionTypeEnum.FREE: 0,
    SubscriptionTypeEnum.BASIC: 10,
    SubscriptionTypeEnum.PREMIUM: 20,
    SubscriptionTypeEnum.CORPORATE_BASIC: 50,
    SubscriptionTypeEnum.CORPORATE_PREMIUM: 100,
}

# Default durations for each subscription type (in days), used to determine the subscription validity period.
DEFAULT_DURATIONS = {
    SubscriptionTypeEnum.FREE: 3650,  # Represents 'unlimited' access for 10 years.
    SubscriptionTypeEnum.BASIC: 30,   # 30 days for basic monthly subscriptions.
    SubscriptionTypeEnum.PREMIUM: 365,  # 365 days for premium yearly subscriptions.
    SubscriptionTypeEnum.CORPORATE_BASIC: 30,  # Corporate basic monthly subscription.
    SubscriptionTypeEnum.CORPORATE_PREMIUM: 365,
}

# Restrictions for each subscription type, dictating access levels and usage limits.
RESTRICTIONS = {
    SubscriptionTypeEnum.FREE: {
        "page_limit": 2,                # Limited access to pages.
        "feature_access": "basic",      # Basic feature set.
    },
    SubscriptionTypeEnum.BASIC: {
        "page_limit": 20,               # Increased access compared to FREE.
        "feature_access": "standard",   # Standard feature set.
    },
    SubscriptionTypeEnum.PREMIUM: {
        "page_limit": "unlimited",      # No limits on access.
        "feature_access": "all",        # Full access to all features.
    },
    SubscriptionTypeEnum.CORPORATE_BASIC: {
        "page_limit": 100,
        "feature_access": "corporate_standard",
        "user_limit": 50,
    },
    SubscriptionTypeEnum.CORPORATE_PREMIUM: {
        "page_limit": "unlimited",
        "feature_access": "corporate_all",
        "user_limit": 200,
    },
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

def get_restrictions(type_enum: SubscriptionTypeEnum) -> Dict[str, Any]:
    """
    Get the restrictions based on the subscription type.

    Args:
        type_enum (SubscriptionTypeEnum): The subscription type.

    Returns:
        Dict[str, Any]: A dictionary of restrictions and access rules for the subscription type.
    """
    return RESTRICTIONS.get(type_enum, {})
