from typing import List
from fastapi import HTTPException, status
from ...schemas import ResponseSchema, BillingDetailsCreate, BillingDetailsUpdate, TokenDataSchema, BillingDetailsRead
from ...models.billing_detail import BillingDetails
from app.helpers.logging_config import get_logger
from app.repositories.billing_repository import BillingRepo

logger = get_logger(__name__)


async def create_billing(billing: BillingDetailsCreate, current_user: TokenDataSchema) -> dict:
    """
    Creates a new billing account if the user does not already have one.
    args:
        billing: the billing account information
        current_user: the current user
    returns:
        dict: a dictionary containing the created billing account information

    """
    user_id = current_user.user_id

    # only Regular users and Corporate Admins can create billing accounts
    if current_user.role_name.strip() not in ['RegularUser', 'CorporateAdmin']:
        raise HTTPException(status_code=403, detail="You do not have permission to create a billing account.")
    
    corporate_id = current_user.corporate_id if current_user.role_name.strip() == 'CorporateAdmin' else None

    existing_billing_account = await BillingRepo.get_by_user_id(user_id)
    
    if existing_billing_account:
        raise HTTPException(status_code=409, detail="User already has a billing account.")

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
    return BillingDetailsRead (
        id=new_billing.id,
        billing_name=new_billing.billing_name,
        corporate_id=new_billing.corporate_id,
        user_id=new_billing.user_id,
        street=new_billing.street,
        city=new_billing.city,
        state=new_billing.state,
        postal_code=new_billing.postal_code,
        country=new_billing.country,
        created_at=new_billing.created_at,
        updated_at=new_billing.updated_at
    )


async def get_billing(user_id: int) -> dict:
    """
    Retrieve billing account(s) for a user.
    args:
        user_id: the id of the user whose billing account is to be retrieved
    returns:
        dict: a dictionary containing the billing account information

    """
    billing_account = await BillingRepo.get_by_user_id(user_id, single=True)
    if not billing_account:
        raise HTTPException(status_code=404, detail=f"No Billing account found for user ID.{user_id}")
    return BillingDetailsRead (
        id=billing_account.id,
        billing_name=billing_account.billing_name,
        corporate_id=billing_account.corporate_id,
        user_id=billing_account.user_id,
        street=billing_account.street,
        city=billing_account.city,
        state=billing_account.state,
        postal_code=billing_account.postal_code,
        country=billing_account.country,
        created_at=billing_account.created_at,
        updated_at=billing_account.updated_at
    )


async def update_billing(user_id: int, billing: BillingDetailsUpdate, current_user: TokenDataSchema) -> dict:
    """
    Update an existing billing account for a user.
    args:
        user_id: the id of the user whose billing account is to be updated
        billing: the updated billing account information
    returns:
        dict: a dictionary containing the updated billing account information
    """
    existing_billing_accounts = await BillingRepo.get_by_user_id(user_id)

    if not existing_billing_accounts:
        raise HTTPException(status_code=404, detail="Billing account not found")
    
    #ensure that the billing account being updated belongs to the user or the user is an Admin
    if current_user.role_name.strip() != 'Admin':
        if existing_billing_accounts[0].user_id != current_user.user_id:
            raise HTTPException(status_code=403, detail="You do not have permission to update this billing account.")

    # Assuming you want to update the first billing account in the list
    existing_billing_account = existing_billing_accounts[0]

    updated_data = billing.dict(exclude_unset=True)
    for key, value in updated_data.items():
        setattr(existing_billing_account, key, value)

    # Update with the correct method signature
    await BillingRepo.update(existing_billing_account.id, **updated_data)

    return BillingDetailsRead (
        id=existing_billing_account.id,
        billing_name=existing_billing_account.billing_name,
        corporate_id=existing_billing_account.corporate_id,
        user_id=existing_billing_account.user_id,
        street=existing_billing_account.street,
        city=existing_billing_account.city,
        state=existing_billing_account.state,
        postal_code=existing_billing_account.postal_code,
        country=existing_billing_account.country,
        created_at=existing_billing_account.created_at,
        updated_at=existing_billing_account.updated_at
    )



async def delete_billing(user_id: int) -> dict:
    """
    This function deletes a billing account for a user.
    args:
        user_id: the id of the user whose billing account is to be deleted
    returns:
        dict: a dictionary containing a message

    """
    existing_billing_accounts = await BillingRepo.get_by_user_id(user_id)

    if not existing_billing_accounts:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Billing account not found.")

    # Assuming you want to delete the first billing account in the list
    existing_billing_account = existing_billing_accounts[0]
    await BillingRepo.delete(existing_billing_account.id)
    return {"message": "Billing account deleted successfully."}