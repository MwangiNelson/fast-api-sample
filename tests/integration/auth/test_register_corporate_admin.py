import pytest
from datetime import datetime, timedelta, timezone
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.schemas import RegisterUser, EmailVerificationSchema, UserRole
from sqlalchemy import text
from app.utils.auth.hashing import hash_password
from app.utils.auth.user_utils import fetch_role_by_name
from app.utils.seeders.create_default_admin import create_default_admin
from app.utils.seeders.role_seeder import seed_roles
from app.utils.seeders.subscription_type_seeder import seed_subscription_types
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

@pytest.mark.asyncio(loop_scope='session')
async def test_register_corporate_admin_success(new_user_data,session, mocker):
    async for session_instance in session:
        # Mock the session to avoid conflicts in the user repository
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles(session_instance)
        await seed_subscription_types(session_instance)


        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/auth/register", json=new_user_data, params={"is_corporate_admin": True})

        # Assertions
        assert response.status_code == 201, f"Expected 201, got {response.status_code}"
        response_json = response.json()
        assert response_json["status"] == "success", f"Expected 'success', got {response_json['status']}"
        assert response_json["message"] == "User registration successful", f"Expected 'User registration successful', got {response_json['message']}"

@pytest.mark.asyncio(loop_scope='session')
async def test_register_corporate_admin_invalid_email(session, mocker):
    async for session_instance in session:
        
        # Registration with invalid email format
        register_data = {
            "fname": "Admin",
            "lname": "Corporate",
            "email": "invalidemail",  # Invalid email format
            "password": "adminpassword123"
        }

        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles(session_instance)
        await seed_subscription_types(session_instance)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/auth/register", json=register_data, params={"is_corporate_admin": True})

        # Assertions
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        response_json = response.json()
        assert response_json["message"] == "Invalid email format", f"Expected 'Invalid email format', got {response_json['message']}"

@pytest.mark.asyncio(loop_scope='session')
async def test_verify_corporate_admin_email(session, mocker):
    async for session_instance in session:
        # Mock session
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles(session_instance)
        await seed_subscription_types(session_instance)
        role = await fetch_role_by_name(UserRole.CORPORATE_ADMIN.value, session_instance)

        # Register and verify a corporate admin
        hashed_password = hash_password("adminpassword123")
        
        new_user = {
            "fname": "Admin",
            "lname": "Corporate",
            "email": "corporateadmin@example.com",
            "password_hash": hashed_password,
            "role_id": role.id,
            "verified": False,
            "reset_code": "validcode123",
            "reset_code_expires": datetime.now(timezone.utc) + timedelta(hours=1)
        }
        insert_query = text("""
            INSERT INTO users (fname, lname, email, password_hash, role_id, verified, reset_code, reset_code_expires)
            VALUES (:fname, :lname, :email, :password_hash, :role_id, :verified, :reset_code, :reset_code_expires)
        """)
        await session_instance.execute(insert_query, new_user)
        await session_instance.commit()

        
        # Perform verification
        verification_data = {
            "email": "corporateadmin@example.com",
            "reset_code": "validcode123"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/auth/verify-email", json=verification_data)

        # Assertions
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        response_json = response.json()
        assert response_json["message"] == "Email verified successfully", f"Expected 'Email verified successfully', got {response_json['message']}"

@pytest.mark.asyncio(loop_scope='session')
async def test_verify_already_verified_corporate_admin(session, mocker):
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles(session_instance)
        await seed_subscription_types(session_instance)
        role = await fetch_role_by_name(UserRole.CORPORATE_ADMIN.value, session_instance)

        # Register a verified corporate admin
        hashed_password = hash_password("adminpassword123")
        new_user = {
            "fname": "Admin",
            "lname": "Corporate",
            "email": "corporateadmin@example.com",
            "password_hash": hashed_password,
            "role_id": role.id,
            "verified": True,  # Already verified
            "reset_code": "validcode123",
            "reset_code_expires": datetime.now(timezone.utc) + timedelta(hours=1)
        }
        insert_query = text("""
            INSERT INTO users (fname, lname, email, password_hash, role_id, verified, reset_code, reset_code_expires)
            VALUES (:fname, :lname, :email, :password_hash, :role_id, :verified, :reset_code, :reset_code_expires)
        """)
        await session_instance.execute(insert_query, new_user)
        await session_instance.commit()

        # Attempt verification again
        verification_data = {
            "email": "corporateadmin@example.com",
            "reset_code": "validcode123"
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/auth/verify-email", json=verification_data)

        # Assertions
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        response_json = response.json()
        assert response_json["message"] == "User already verified.", f"Expected 'User already verified.', got {response_json['message']}"


@pytest.mark.asyncio(loop_scope='session')
async def test_verify_expired_reset_code(session, mocker):
    async for session_instance in session:
        # Seed roles and subscription types
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles(session_instance)
        await seed_subscription_types(session_instance)
        role = await fetch_role_by_name(UserRole.CORPORATE_ADMIN.value, session_instance)

        # Insert a user with an expired reset code
        expired_code = "expiredcode123"
        expired_time = datetime.now(timezone.utc) - timedelta(hours=1)  # Set to past time
        new_user = {
            "fname": "Expired",
            "lname": "User",
            "email": "expired@example.com",
            "password_hash": hash_password("expiredpassword123"),
            "role_id": role.id,
            "verified": False,
            "reset_code": expired_code,
            "reset_code_expires": expired_time
        }
        insert_query = text("""
            INSERT INTO users (fname, lname, email, password_hash, role_id, verified, reset_code, reset_code_expires)
            VALUES (:fname, :lname, :email, :password_hash, :role_id, :verified, :reset_code, :reset_code_expires)
        """)
        await session_instance.execute(insert_query, new_user)
        await session_instance.commit()

        # Attempt to verify with expired reset code
        verification_data = {
            "email": "expired@example.com",
            "reset_code": expired_code
        }
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/auth/verify-email", json=verification_data)

        # Assertions
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        response_json = response.json()
        assert response_json["message"] == "Verification code has expired. Please request a new one.", f"Expected 'Verification code has expired. Please request a new one.', got {response_json['message']}"

@pytest.mark.asyncio(loop_scope='session')
async def test_register_corporate_admin_missing_corporate_data(session, mocker):
    async for session_instance in session:
        # Mock session and seed roles and subscriptions
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await seed_roles(session_instance)
        await seed_subscription_types(session_instance)

        # Attempt registration as a corporate admin without company name
        missing_corporate_data = {
            "fname": "Admin",
            "lname": "Corporate",
            "email": "mtsumijr@gmail.com", # you need a valid email here
            "password": "adminpassword123",
            # Missing company_name and other corporate details
        }

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.post("/auth/register", json=missing_corporate_data, params={"is_corporate_admin": True})

        # Assertions
        assert response.status_code == 400, f"Expected 400, got {response.status_code}"
        response_json = response.json()
        assert response_json["message"] == "Company name and address are required for corporate admin registration.", \
            f"Expected 'Company name and address are required for corporate admin registration.', got {response_json['message']}"

# @pytest.mark.asyncio(loop_scope='session')
# async def test_register_corporate_admin_special_characters_company_name(session, mocker):
#     async for session_instance in session:
#         # Mock session and seed roles and subscriptions
#         mocker.patch('app.repositories.user_repository.db.session', session_instance)
#         await seed_roles(session_instance)
#         await seed_subscription_types(session_instance)

#         # Attempt registration as a corporate admin with special characters in company name
#         special_characters_data = {
#             "fname": "Admin",
#             "lname": "Corporate",
#             "email": "special@example.com",
#             "password": "adminpassword123",
#             "company_name": "<script>alert('XSS');</script>",  # Special characters
#             "company_address": "123 Main St.",
#             "industry": "Tech"
#         }

#         async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
#             response = await ac.post("/auth/register", json=special_characters_data, params={"is_corporate_admin": True})

#         # Assertions
#         assert response.status_code == 400, f"Expected 400, got {response.status_code}"
#         response_json = response.json()
#         assert response_json["message"] == "Company name contains invalid characters.", \
#             f"Expected 'Company name contains invalid characters.', got {response_json['message']}"
