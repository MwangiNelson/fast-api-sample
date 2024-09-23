from fastapi import HTTPException
from app.config import db
from app.schemas import PaymentMethodCreateSchema, TokenDataSchema
from app.models.payment_methods import PaymentMethod, PaymentMethodStatus, PaymentMethodType
from app.repositories.payment_method_repository import PaymentMethodRepo
from app.repositories.user_repository import UserRepo
from app.repositories.corporate_repository import CorporateRepo
from app.helpers.logging_config import get_logger

logger = get_logger(__name__)

async def add_payment_method(
    payment_data: PaymentMethodCreateSchema, 
    current_user: TokenDataSchema
) -> dict:
    """
    Adds a new payment method for the corporate based on the corporate admin's input.

    Returns:
        dict: A dictionary with basic payment method details like ID, method name, and status.
    """
    try:
        # Fetch the user details based on the user_id from the current_user token
        user = await UserRepo.get_by_id(current_user.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        # Fetch the corporate details using the corporate_id from the user record
        corporate = await CorporateRepo.get_by_id(user.corporate_id)
        if not corporate:
            raise HTTPException(status_code=404, detail="Corporate not found.")

        # Create a new PaymentMethod object
        new_payment_method = PaymentMethod(
            corporate_id=user.corporate_id,
            address=payment_data.address,
            method_name=PaymentMethodType(payment_data.method_name),
            payment_details=payment_data.payment_details,
            status=payment_data.status or "active",
        )

        # Save to the database using the repository
        await PaymentMethodRepo.create(db, new_payment_method)

        # Return a dictionary with relevant details
        return {
            "id": new_payment_method.id,
            "method_name": new_payment_method.method_name.value,
            "status": new_payment_method.status,
            "created_at": new_payment_method.created_at
        }
    
    except HTTPException as e:
        logger.error(f"Error adding payment method: {e.detail}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error while adding payment method: {e}")
        raise HTTPException(status_code=500, detail="An error occurred while adding the payment method.")


async def get_payment_methods(current_user: TokenDataSchema):
    """
    Fetches all payment methods associated with the corporate.
    """
    try:
        # Fetch the user details based on the user_id from the current_user token
        user = await UserRepo.get_by_id(current_user.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        # Fetch the corporate details using the corporate_id from the user record
        corporate = await CorporateRepo.get_by_id(user.corporate_id)
        if not corporate:
            raise HTTPException(status_code=404, detail="Corporate not found.")

        # Fetch payment methods associated with the corporate
        payment_methods = await PaymentMethodRepo.get_by_corporate_id(db, user.corporate_id)
        def truncate_payment_details(payment_details: str) -> str:
            return f"**** **** **** {payment_details[-4:]}"
        payment_method_list = [
            {
                "id": pm.id,
                "method_name": pm.method_name.value,
                "payment_details": truncate_payment_details(pm.payment_details),
                "status": pm.status,
                "address": pm.address,
                "created_at": pm.created_at,
                "updated_at": pm.updated_at
            } for pm in payment_methods
        ]
        return payment_method_list
    except HTTPException as e:
        logger.error(f"Error fetching payment methods: {e.detail}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error while fetching payment methods: {e}")
        raise HTTPException(status_code=500, detail="An error occurred while fetching payment methods.")

async def update_existing_payment_method(
    method_id: int,
    payment_data: PaymentMethodCreateSchema,
    current_user: TokenDataSchema
) -> dict:
    """
    Updates an existing payment method for the corporate admin.
    
    Args:
        method_id (int): The ID of the payment method to be updated.
        payment_data (PaymentMethodCreateSchema): The new payment method data.
        current_user (TokenDataSchema): The authenticated corporate admin user.
        
    Returns:
        dict: A dictionary with the updated payment method details.
    """
    try:
        # Fetch the user details based on the user_id from the current_user token
        user = await UserRepo.get_by_id(current_user.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        # Fetch the corporate details using the corporate_id from the user record
        corporate = await CorporateRepo.get_by_id(user.corporate_id)
        if not corporate:
            raise HTTPException(status_code=404, detail="Corporate not found.")
        
        # Fetch the payment method by its ID
        payment_method = await PaymentMethodRepo.get_by_id(db, method_id)
        if not payment_method or payment_method.corporate_id != user.corporate_id:
            raise HTTPException(status_code=404, detail="Payment method not found.")

        # Update the payment method with new data
        payment_method.method_name = payment_data.method_name
        payment_method.address = payment_data.address
        payment_method.payment_details = payment_data.payment_details
        payment_method.status = payment_data.status or PaymentMethodStatus.ACTIVE

        # Save changes
        await PaymentMethodRepo.update(db, payment_method)

        # Return the updated payment method
        return {
            "id": payment_method.id,
            "method_name": payment_method.method_name.value,
            "status": payment_method.status,
            "created_at": payment_method.created_at,
            "updated_at": payment_method.updated_at
        }
    except HTTPException as e:
        logger.error(f"Error updating payment method: {e.detail}")
        raise
    except Exception as e:
        logger.error(f"Error updating payment method: {e}")
        raise HTTPException(status_code=500, detail="An error occurred while updating the payment method.")


async def delete_existing_payment_method(
    method_id: int,
    current_user: TokenDataSchema
) -> bool:
    """
    Deletes an existing payment method for the corporate admin.
    
    Args:
        method_id (int): The ID of the payment method to be deleted.
        current_user (TokenDataSchema): The authenticated corporate admin user.
        
    Returns:
        bool: True if the deletion was successful, False otherwise.
    """
    try:
        # Fetch the user details based on the user_id from the current_user token
        user = await UserRepo.get_by_id(current_user.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        # Fetch the corporate details using the corporate_id from the user record
        corporate = await CorporateRepo.get_by_id(user.corporate_id)
        if not corporate:
            raise HTTPException(status_code=404, detail="Corporate not found.")
        
        # Fetch the payment method by its ID
        payment_method = await PaymentMethodRepo.get_by_id(db, method_id)
        if not payment_method or payment_method.corporate_id != user.corporate_id:
            raise HTTPException(status_code=404, detail="Payment method not found.")

        # Delete the payment method
        return await PaymentMethodRepo.delete_by_id(db, method_id)
    except HTTPException as e:
        logger.error(f"Error deleting payment method: {e.detail}")
        raise
    except Exception as e:
        logger.error(f"Error deleting payment method: {e}")
        raise HTTPException(status_code=500, detail="An error occurred while deleting the payment method.")
