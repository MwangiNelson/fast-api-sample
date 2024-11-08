import pytest
from app.models.wallet import Wallet
from app.utils.seeders.role_seeder import seed_roles
from app.repositories.wallet_repository import WalletRepo

@pytest.mark.asyncio(loop_scope='session')
async def test_get_or_create_wallet_creates_new_wallet(mocker, session, create_user):
    """
    Test that get_or_create_wallet creates a new wallet when one does not exist, using mocked user and corporate IDs.
    """
    async for session_instance in session:

        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)
        # Set up a new user with `RegularUser` role
        user = await create_user(
            session_instance,
            role_name="RegularUser",
            email="testuser@example.com"
        )
        
        # Use the created user's ID in the test, will always be 1 for the first user
        mocked_user_id = 1

        # Mock database session globally
        mocker.patch('app.repositories.wallet_repository.db.session', session_instance)

        # Ensure no wallet exists initially by mocking `get_by_id` to return None
        mocker.patch('app.repositories.wallet_repository.WalletRepo.get_by_id', return_value=None)
        
        # Call the method to create a wallet
        wallet = await WalletRepo.get_or_create_wallet(user_id=mocked_user_id, corporate_id=None)
        
        # Assertions
        assert wallet.user_id == mocked_user_id
        assert wallet.balance == 0  # Default balance
        assert wallet.currency == "KES"  # Default currency
        assert isinstance(wallet, Wallet)

@pytest.mark.asyncio(loop_scope='session')
async def test_get_or_create_wallet_returns_existing_wallet(mocker, session, create_user):
    """
    Test that get_or_create_wallet returns an existing wallet if found.
    """
    async for session_instance in session:
        # Patch session to seed roles
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Create a new user with the `RegularUser` role
        user = await create_user(
            session_instance,
            role_name="RegularUser",
            email="existinguser@example.com"
        )

        mocked_user_id = 1  # First user ID in session

        # Mock the query result to return an existing wallet
        existing_wallet = Wallet(id=1, user_id=mocked_user_id, balance=100, currency="KES")
        mocker.patch('app.repositories.wallet_repository.db.execute', return_value=mocker.Mock(scalar_one_or_none=lambda: existing_wallet))

        # Call `get_or_create_wallet` to retrieve the wallet
        wallet = await WalletRepo.get_or_create_wallet(user_id=mocked_user_id, corporate_id=None)
        
        # Assertions to confirm the retrieved wallet matches the mock
        assert wallet == existing_wallet
        assert wallet.balance == 100, f"Expected balance 100, got {wallet.balance}"
        assert wallet.currency == "KES", f"Expected currency 'KES', got {wallet.currency}"

@pytest.mark.asyncio(loop_scope='session')
async def test_update_wallet_balance_increase_balance(mocker, session):
    """
    Test that update_wallet_balance correctly increases the balance.
    """
    async for session_instance in session:

        # Mock the database session globally
        mocker.patch('app.repositories.wallet_repository.db.session', session_instance)
        wallet = Wallet(id=1, user_id=1, balance=100)
        mocker.patch('app.repositories.wallet_repository.WalletRepo.get_by_id', return_value=wallet)
        
        # Call method to increase balance by 50
        updated_wallet = await WalletRepo.update_wallet_balance(wallet_id=wallet.id, amount=50, increase=True)
        
        # Assertions
        assert updated_wallet.balance == 150

@pytest.mark.asyncio(loop_scope='session')
async def test_update_wallet_balance_decrease_balance(mocker, session):
    """
    Test that update_wallet_balance correctly decreases the balance.
    """
    async for session_instance in session:

        # Mock the database session globally
        mocker.patch('app.repositories.wallet_repository.db.session', session_instance)
        wallet = Wallet(id=1, user_id=1, balance=100)
        mocker.patch('app.repositories.wallet_repository.WalletRepo.get_by_id', return_value=wallet)
        
        # Call method to decrease balance by 20
        updated_wallet = await WalletRepo.update_wallet_balance(wallet_id=wallet.id, amount=20, increase=False)
        
        # Assertions
        assert updated_wallet.balance == 80

@pytest.mark.asyncio(loop_scope='session')
async def test_get_or_create_wallet_creates_for_non_existent_user(mocker, session, create_user):
    """
    Test that get_or_create_wallet creates a new wallet when no wallet exists for a given user.
    """
    async for session_instance in session:
        # Patch session for role seeding
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)
        
        # Create a user with RegularUser role
        user = await create_user(
            session_instance,
            role_name="RegularUser",
            email="newuser@example.com"
        )

        # Use the created user's ID in the test
        mocked_user_id = 1

        # Mock the database session
        mocker.patch('app.repositories.wallet_repository.db.session', session_instance)

        # Ensure no wallet exists initially by mocking `get_by_id` to return None
        mocker.patch('app.repositories.wallet_repository.db.execute', return_value=mocker.Mock(scalar_one_or_none=lambda: None))

        # Call the method to create a wallet
        wallet = await WalletRepo.get_or_create_wallet(user_id=mocked_user_id, corporate_id=None)
        
        # Assertions
        assert wallet.user_id == mocked_user_id
        assert wallet.balance == 0
        assert wallet.currency == "KES"



@pytest.mark.asyncio(loop_scope='session')
async def test_update_wallet_balance_decrease(mocker, session):
    """
    Test that update_wallet_balance correctly decreases the balance.
    """
    async for session_instance in session:
        # Set up an existing wallet with initial balance of 100
        existing_wallet = Wallet(id=1, user_id=1, balance=100, currency="KES")
        mocker.patch('app.repositories.wallet_repository.WalletRepo.get_by_id', return_value=existing_wallet)

        mocker.patch('app.repositories.wallet_repository.db.session', session_instance)

        # Call method to decrease balance by 30
        updated_wallet = await WalletRepo.update_wallet_balance(wallet_id=1, amount=30, increase=False)
        
        # Assertion
        assert updated_wallet.balance == 70


@pytest.mark.asyncio(loop_scope='session')
async def test_update_wallet_balance_wallet_not_found(mocker, session):
    """
    Test that updating the balance of a non-existent wallet raises a ValueError.
    """
    async for session_instance in session:
        # Mock get_by_id to return None, simulating a non-existent wallet
        mocker.patch('app.repositories.wallet_repository.WalletRepo.get_by_id', return_value=None)

        # Call update_wallet_balance and assert it raises a ValueError
        with pytest.raises(ValueError, match="Wallet not found"):
            await WalletRepo.update_wallet_balance(wallet_id=999, amount=50, increase=True)

@pytest.mark.asyncio
async def test_get_or_create_wallet_invalid_user_id():
    """Test that get_or_create_wallet raises ValueError for negative user_id."""
    with pytest.raises(ValueError, match="user_id must be a non-negative integer"):
        await WalletRepo.get_or_create_wallet(user_id=-1)

@pytest.mark.asyncio
async def test_get_or_create_wallet_invalid_corporate_id():
    """Test that get_or_create_wallet raises ValueError for negative corporate_id."""
    with pytest.raises(ValueError, match="corporate_id must be a non-negative integer"):
        await WalletRepo.get_or_create_wallet(user_id=1, corporate_id=-1)

@pytest.mark.asyncio
async def test_update_wallet_balance_invalid_wallet_id():
    """Test that update_wallet_balance raises ValueError for negative wallet_id."""
    with pytest.raises(ValueError, match="wallet_id must be a non-negative integer"):
        await WalletRepo.update_wallet_balance(wallet_id=-1, amount=100)

@pytest.mark.asyncio
async def test_update_wallet_balance_invalid_amount():
    """Test that update_wallet_balance raises ValueError for non-positive amount."""
    with pytest.raises(ValueError, match="Amount must be a positive integer"):
        await WalletRepo.update_wallet_balance(wallet_id=1, amount=0)
    
    with pytest.raises(ValueError, match="Amount must be a positive integer"):
        await WalletRepo.update_wallet_balance(wallet_id=1, amount=-100)

@pytest.mark.asyncio
async def test_update_wallet_balance_wallet_not_found(mocker):
    """Test that update_wallet_balance raises ValueError when wallet is not found."""
    # Mock get_by_id to return None, simulating a non-existent wallet
    mocker.patch('app.repositories.wallet_repository.WalletRepo.get_by_id', return_value=None)
    
    with pytest.raises(ValueError, match="Wallet not found"):
        await WalletRepo.update_wallet_balance(wallet_id=999, amount=100)
