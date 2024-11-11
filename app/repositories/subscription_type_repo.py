from app.repositories.base_repository import BaseRepo
from app.models.subscription_type import SubscriptionType

class SubscriptionTypeRepo(BaseRepo):
    model = SubscriptionType
