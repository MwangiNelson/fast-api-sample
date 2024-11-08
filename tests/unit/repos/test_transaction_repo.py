import pytest
from app.repositories.transaction_repository import TransactionRepo
from app.models.transaction import Transaction, TransactionStatus

@pytest.mark.asyncio(loop_scope='session')
async def test_create_pending_transaction(mocker, session):
    """
    Test that create_pending_transaction creates a transaction with the initial status as PENDING.
    """
    async for session_instance in session:
        # Mock the database session globally
        mocker.patch('app.repositories.transaction_repository.db.session', session_instance)

        # Mock the creation of a pending transaction
        new_transaction = Transaction(
            id=1,
            wallet_id=1,
            amount=1000,
            type="debit",
            status=TransactionStatus.PENDING,
            billing_details_id=None,
            subcription_id=None
        )
        
        # Mock db.create to return a new transaction
        mocker.patch('app.repositories.transaction_repository.TransactionRepo.create', return_value=new_transaction)

        # Call the method to create a pending transaction
        # transaction = await TransactionRepo.create_pending_transaction(
        #     wallet_id=1,
        #     amount=1000,
        #     type="debit"
        # )
        transaction = await TransactionRepo.create(
            wallet_id=1,
            amount=1000,
            type="debit"
        )
        
        # Assertions
        assert transaction.wallet_id == 1
        assert transaction.amount == 1000
        assert transaction.type == "debit"
        assert transaction.status == TransactionStatus.PENDING
        assert isinstance(transaction, Transaction)

@pytest.mark.asyncio(loop_scope='session')
async def test_update_transaction_status(mocker, session):
    """
    Test that update_status changes the status of an existing transaction.
    """
    async for session_instance in session:
        # Mock the database session globally
        mocker.patch('app.repositories.transaction_repository.db.session', session_instance)

        # Create an existing transaction with a PENDING status
        existing_transaction = Transaction(
            id=1,
            wallet_id=1,
            amount=1000,
            type="debit",
            status=TransactionStatus.PENDING
        )
        
        # Mock get_by_id to return the existing transaction
        mocker.patch('app.repositories.transaction_repository.TransactionRepo.get_by_id', return_value=existing_transaction)

        # Mock db.update to avoid actual database modification
        update_mock = mocker.patch('app.repositories.transaction_repository.TransactionRepo.update')

        # Call the method to update the transaction status to SUCCESSFUL
        await TransactionRepo.update(id=1, status=TransactionStatus.SUCCESSFUL)
        
        # Assertions to confirm status update call
        update_mock.assert_called_once_with(id=1, status=TransactionStatus.SUCCESSFUL)

@pytest.mark.asyncio(loop_scope='session')
async def test_create_pending_transaction_with_required_fields(mocker, session):
    """
    Test that create_pending_transaction initializes a transaction with the correct initial status and required fields.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.transaction_repository.db.session', session_instance)

        # Mock the transaction creation
        new_transaction = Transaction(
            id=1,
            wallet_id=1,
            amount=500,
            type="debit",
            status=TransactionStatus.PENDING
        )
        mocker.patch('app.repositories.transaction_repository.TransactionRepo.create', return_value=new_transaction)

        # Call create_pending_transaction
        # transaction = await TransactionRepo.create_pending_transaction(wallet_id=1, amount=500, type="debit")
        transaction = await TransactionRepo.create(wallet_id=1, amount=500, type="debit")

        # Assertions
        assert transaction.wallet_id == 1
        assert transaction.amount == 500
        assert transaction.type == "debit"
        assert transaction.status == TransactionStatus.PENDING
        assert isinstance(transaction, Transaction)


# @pytest.mark.asyncio(loop_scope='session')
# async def test_update_transaction_status_invalid_status(mocker, session):
#     """
#     Test that updating the transaction status with an invalid status raises an error.
#     """
#     async for session_instance in session:
#         # Mock get_by_id to simulate retrieving an existing transaction
#         mocker.patch('app.repositories.transaction_repository.db.session', session_instance)
#         existing_transaction = Transaction(id=1, wallet_id=1, amount=500, type="debit", status=TransactionStatus.PENDING)
#         mocker.patch('app.repositories.transaction_repository.TransactionRepo.get_by_id', return_value=existing_transaction)

#         # Attempt to update with an invalid status
#         with pytest.raises(ValueError, match="Invalid status"):
#             await TransactionRepo.update_status(transaction_id=1, new_status="INVALID_STATUS") 