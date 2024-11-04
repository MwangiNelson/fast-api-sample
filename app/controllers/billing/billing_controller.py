from typing import List
from fastapi import HTTPException, status
from ...schemas import ResponseSchema, BillingDetailsCreate, BillingDetailsUpdate, TokenDataSchema, BillingDetailsRead
from ...models.billing_detail import BillingDetails
from app.helpers.logging_config import get_logger
from app.repositories.billing_repository import BillingRepo

logger = get_logger(__name__)


async def create_billing(billing: BillingDetailsCreate, current_user: TokenDataSchema) -> dict:
    """Creates a new billing account if the user does not already have one."""
    user_id = current_user.user_id
    corporate_id = current_user.corporate_id if current_user.role_name.strip() == 'CorporateAdmin' else None

    existing_billing_account = await BillingRepo.get_by_user_id(user_id)
    
    if existing_billing_account:
        logger.error("Billing account already exists for user ID %s", user_id)
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Billing account already exists for this user.")

    new_billing = BillingDetails(
        billing_name=billing.billing_name,
        corporate_id=corporate_id,
        user_id=user_id,
        street=billing.street,
        city=billing.city,
        state=billing.state,
        postal_code=billing.postal_code,
        country=billing.country
    )
    await BillingRepo.create(new_billing)
    logger.info("Billing account created for user ID %s, corporate ID %s", user_id, corporate_id)
    return BillingDetailsCreate.from_orm(new_billing).dict()


async def get_billing(user_id: int, current_user: TokenDataSchema) -> dict:
    """Retrieve billing account(s) for a user."""
    billing_accounts = await BillingRepo.get_by_user_id(user_id)
    
    if not billing_accounts:
        logger.error("No billing account found for user ID %s", user_id)
        raise HTTPException(status_code=404, detail="Billing account not found")

    # Ensure billing_accounts is a list; if it's a single object, wrap it in a list
    if not isinstance(billing_accounts, list):
        billing_accounts = [billing_accounts]
    
    # Wrap the list in a dictionary
    return {"data": [BillingDetailsRead.from_orm(account).dict() for account in billing_accounts]}



async def update_billing(user_id: int, billing: BillingDetailsUpdate, current_user: TokenDataSchema) -> dict:
    existing_billing_accounts = await BillingRepo.get_by_user_id(user_id)

    if not existing_billing_accounts:
        logger.error("No billing account found for user ID %s", user_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Billing account not found.")

    # Assuming you want to update the first billing account in the list
    existing_billing_account = existing_billing_accounts[0]

    updated_data = billing.dict(exclude_unset=True)
    for key, value in updated_data.items():
        setattr(existing_billing_account, key, value)

    # Update with the correct method signature
    await BillingRepo.update(existing_billing_account.id, **updated_data)
    logger.info("Billing account updated for user ID %s", user_id)

    return BillingDetailsRead.from_orm(existing_billing_account).dict()



async def delete_billing(user_id: int, current_user: TokenDataSchema) -> dict:
    existing_billing_accounts = await BillingRepo.get_by_user_id(user_id)

    if not existing_billing_accounts:
        logger.error("No billing account found for user ID %s", user_id)
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Billing account not found.")

    # Assuming you want to delete the first billing account in the list
    existing_billing_account = existing_billing_accounts[0]

    await BillingRepo.delete(existing_billing_account.id)
    logger.info("Billing account deleted for user ID %s", user_id)

    return {"message": "Billing account deleted successfully."}