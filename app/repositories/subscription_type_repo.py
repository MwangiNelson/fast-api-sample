from app.repositories.base_repository import BaseRepo
from app.models.subscription_type import SubscriptionType
from app.config import db

class SubscriptionTypeRepo(BaseRepo):
    model = SubscriptionType
