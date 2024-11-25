# tests/test_utils.py

from app.models.corporate import VerificationStatus
from app.utils.auth.hashing import hash_password
from app.utils.seeders.role_seeder import seed_roles
from sqlalchemy import select, text
from app.models.role import Role
from app.main import app
from app.models.user import User
from app.models.kyc_document import DocumentType
from app.models.subscription import Subscription
from app.models.subscription_type import SubscriptionType
from datetime import datetime, timedelta
from app.schemas import SubscriptionTypeEnum, UserRole
from app.utils.config.subscription_type_config import get_default_amount, get_default_duration
from httpx import AsyncClient, ASGITransport
import json

import logging

logger = logging.getLogger(__name__)

async def create_admin_locally(session):
    """
    Localized function to create an admin user for testing purposes.
    This ensures the admin is created using the same session context as the tests.
    """
    # Check if the Admin role exists
    role_result = await session.execute(select(Role).where(Role.role_name == "Admin"))
    admin_role = role_result.scalars().first()

    if admin_role is None:
        # If the Admin role does not exist, create it first
        admin_role = Role(role_name="Admin", permissions={})
        session.add(admin_role)
        await session.commit()

    # Check if the admin user exists
    admin_result = await session.execute(select(User).where(User.email == "mtsumijr@gmail.com"))
    existing_admin = admin_result.scalars().first()

    if existing_admin is None:
        # Create a new admin user if not exists
        admin_user = User(
            id=1,
            fname="Admin",
            lname="User",
            email="alymtsumi@gmail.com",
            password_hash="securepassword",  # Use a hashed password in practice
            role_id=admin_role.id,
            verified=True
        )
        session.add(admin_user)
        await session.commit()
        print("Admin user created successfully.")
    else:
        print("Admin user already exists.")


async def seed_roles_locally(session):
    """
    Localized seeding function for roles to be used in tests.
    This function adds roles necessary for testing purposes, independent of global seeding logic.
    It checks if the roles are already present and only adds missing roles.
    """
    # Fetch existing role names to avoid duplication
    existing_roles = await session.execute(select(Role.role_name))
    existing_role_names = {role[0] for role in existing_roles.fetchall()}

    roles_to_add = []

    # Add roles required for tests if not already present
    if "RegularUser" not in existing_role_names:
        regular_user_role = Role(role_name="RegularUser", permissions={
            "billing": ["view_own", "update_billing_info_own", "delete_billing_info_own"],
            "wallet": ["view_balance_own", "deposit_funds_own"]
        })
        roles_to_add.append(regular_user_role)

    if "Admin" not in existing_role_names:
        admin_role = Role(role_name="Admin", permissions={})
        roles_to_add.append(admin_role)
    
    if "CorporateAdmin" not in existing_role_names:
        corporate_admin_role = Role(role_name="CorporateAdmin", permissions={
            "billing": ["create_billing_info_own", "view_own", "update_billing_info_own", "delete_billing_info_own"],
            "wallet": ["view_balance_own", "deposit_funds_own"]
        })
        roles_to_add.append(corporate_admin_role)

    if "CorporateUser" not in existing_role_names:
        corporate_user_role = Role(role_name="CorporateUser", permissions={})
        roles_to_add.append(corporate_user_role)
        
    # Add roles to session and commit if there are new roles to add
    if roles_to_add:
        session.add_all(roles_to_add)
        await session.commit()

    # Verify that roles were added successfully
    final_roles = await session.execute(select(Role.role_name))
    final_role_names = {role[0] for role in final_roles.fetchall()}

    # Check if the required roles are seeded correctly
    missing_roles = {"RegularUser", "Admin", "CorporateUser", "CorporateAdmin"} - final_role_names

    if missing_roles:
        raise Exception(f"Failed to seed roles: {', '.join(missing_roles)}")
    else:
        print("Roles seeded successfully.")





async def seed_user_with_unverified_email(session, expired=False, verified=False):
    """
    Localized seeding function to create a user with an unverified email.
    This function is useful for tests that require a user with an unverified email.
    """

    #get regular user role
    role_result = await session.execute(select(Role).where(Role.role_name == "RegularUser"))
    regular_user_role = role_result.scalars().first()
    role_id = regular_user_role.id
    # expire_date = datetime.now() + timedelta(minutes=5)
    if expired:
        expire_date = datetime.now() - timedelta(hours=1)
        logger.info(f"Reset code expired at: {expire_date}")
    else:
        expire_date = datetime.now() + timedelta(minutes=5)
    
    logger.info(f"Reset code expires at: {expire_date}")

    verified = verified
    user_data = User(
        fname="Test",
        lname="User",
        email="joetest@gmail.com",
        password_hash="securepassword",  # Use a hashed password in practice
        role_id=role_id,
        verified=verified,
        reset_code="123456",
        reset_code_expires=expire_date
    )
    session.add(user_data)
    await session.commit()
    await session.refresh(user_data)
    #print user id
    print(f"User created with id: {user_data.id}and email: {user_data.email} and reset code: {user_data.reset_code}")
    return user_data


async def seed_subscription(session, user_id=None, corporate_id=None, subscription_type_id=None, billing_id=None):
    """
    Seed a subscription for a user or corporate.
    """
    # await seed subtype
    await seed_subscription_types(session)
    subscription_type_id = 2

    # Insert the subscription
    subscription_data = {
        "user_id": user_id,
        "corporate_id": corporate_id,
        "subscription_type_id": subscription_type_id,
        "billing_details_id": billing_id,
        "start_date": datetime.now(),
        "end_date": datetime.now() + timedelta(days=30),
        "status": "ACTIVE",
        "updated_at": datetime.now()
    }

    insert_subscription_query = text("""
        INSERT INTO subscriptions (
            user_id, corporate_id, subscription_type_id, billing_details_id, start_date, end_date, status, updated_at
        )
        VALUES (
            :user_id, :corporate_id, :subscription_type_id, :billing_details_id, :start_date, :end_date, :status, :updated_at
        )
    """)

    await session.execute(insert_subscription_query, subscription_data)
    await session.commit()
    return subscription_data

async def seed_subscription_types(session):
    """Seed subscription types into the database."""
    subscription_types = [
        {
            "name": "FREE", 
            "amount": 0, 
            "duration_in_days": 3650, 
            "page_limit": 2, 
            "report_limit": 5, 
            "upload_frequency": "monthly", 
            "features": json.dumps([
                "Limited access to basic features",
                "Monthly report summary",
                "Limited page analysis"
            ]), 
            "description": "Free plan with basic access to limited features.",
            "is_corporate": False, 
            "is_active": True
        },
        {
            "name": "BASIC", 
            "amount": 10, 
            "duration_in_days": 30, 
            "page_limit": 20, 
            "report_limit": 10, 
            "upload_frequency": "weekly", 
            "features": json.dumps([
                "Analysis of up to 200 pages per month",
                "Simple spending breakdown by category",
                "Email report of monthly analysis"
            ]), 
            "description": "Basic plan with more features and higher limits.",
            "is_corporate": False, 
            "is_active": True
        },
        {
            "name": "PREMIUM", 
            "amount": 20, 
            "duration_in_days": 365, 
            "page_limit": None,  # Unlimited access
            "report_limit": 50, 
            "upload_frequency": "daily", 
            "features": json.dumps([
                "Unlimited page analysis",
                "Advanced spending insights",
                "Customizable reports and dashboards"
            ]), 
            "description": "Premium plan with full access to all features.",
            "is_corporate": False, 
            "is_active": True
        },
        {
            "name": "CORPORATE_PAYG", 
            "amount": 0, 
            "duration_in_days": 3650, 
            "page_limit": 5, 
            "report_limit": 5, 
            "upload_frequency": "monthly", 
            "features": json.dumps([
                "Limited access to basic features",
                "Monthly report summary",
                "Limited page analysis"
            ]), 
            "description": "Corporate pay-as-you-go plan with basic access to limited features.",
            "is_corporate": True,
            "is_active": True
        },

        {
            "name": "PAY_AS_YOU_GO",
            "amount": 0,
            "duration_in_days": 3650,
            "page_limit": 5,
            "report_limit": 5,
            "upload_frequency": "monthly",
            "features": json.dumps([
                "Limited access to basic features",
                "Monthly report summary",
                "Limited page analysis"
            ]),

            "description": "Pay-as-yougo plan with basic access to limited features.",
            "is_corporate": False,
            "is_active": True
        }
    ]

    for sub_type in subscription_types:
        insert_query = text("""
            INSERT INTO subscription_types (
                name, amount, duration_in_days, page_limit, report_limit, 
                upload_frequency, features, description, is_corporate, is_active
            )
            VALUES (
                :name, :amount, :duration_in_days, :page_limit, :report_limit, 
                :upload_frequency, :features, :description, :is_corporate, :is_active
            )
            ON DUPLICATE KEY UPDATE 
                amount = VALUES(amount),
                duration_in_days = VALUES(duration_in_days),
                page_limit = VALUES(page_limit),
                report_limit = VALUES(report_limit),
                upload_frequency = VALUES(upload_frequency),
                features = VALUES(features),
                description = VALUES(description),
                is_corporate = VALUES(is_corporate),
                is_active = VALUES(is_active)
        """)
        await session.execute(insert_query, sub_type)

    await session.commit()


#seed corporate 
async def seed_corporate_and_user(session):
    """
    Seed a corporate and a corporate admin user into the database for testing.
    """
    # Seed roles
    # Insert mock corporate entity
    corporate_data = {
        "id": 1,
        "corporate_name": "Corporate Example Ltd",
        "corporate_address": "123 Corporate Lane, Corporate City",
        "industry": "Technology",
        "verification_status": VerificationStatus.PENDING.value
    }
    insert_corporate_query = text("""
        INSERT INTO corporates (id, corporate_name, corporate_address, industry, verification_status)
        VALUES (:id, :corporate_name, :corporate_address, :industry, :verification_status)
    """)
    await session.execute(insert_corporate_query, corporate_data)
    await session.commit()

    # Fetch the corporate admin role
    role_result = await session.execute(select(Role).where(Role.role_name == "CorporateAdmin"))
    corporate_admin_role = role_result.scalars().first()
    role_id = corporate_admin_role.id

    
    # Insert mock corporate admin
    new_user = {
        "id": 12345,
        "fname": "Admin",
        "lname": "Corporate",
        "email": "admin@gmail.com",
        "password_hash": hash_password("securepassword123"),
        "role_id": role_id,
        "verified": True,
        "corporate_id": 1,
        "is_blocked": False
    }

    insert_user_query = text("""
        INSERT INTO users (id, fname, lname, email, password_hash, role_id, verified, corporate_id, is_blocked)
        VALUES (:id, :fname, :lname, :email, :password_hash, :role_id, :verified, :corporate_id, :is_blocked)
    """)
    await session.execute(insert_user_query, new_user)
    await session.commit()
    return corporate_data, new_user

async def seed_corporate_kyc_docs(session):
    """
    Seed KYC documents for a corporate entity into the database for testing.
    """
    # Insert mock KYC documents for the corporate
    kyc_docs = [
        {
            "corporate_id": 1,
            "uploaded_by_user_id": 12345,
            "document_type": "Company_PIN",
            "file_path": "corporate_kyc_docs/corporate_id_doc.pdf"
        },
        {
            "corporate_id": 1,
            "uploaded_by_user_id": 12345,
            "document_type": "Company_Address",
            "file_path": "corporate_kyc_docs/corporate_license.pdf"
        },
        {
            "corporate_id": 1,
            "uploaded_by_user_id": 12345,
            "document_type": "Company_Address",
            "file_path": "corporate_kyc_docs/corporate_tax_cert.pdf"
        }
    ]

    return corporate_data

#seed billing for a user or corporate
async def seed_billing(session, user_id=None, corporate_id=None):
    """
    Seed billing details for a user or corporate.
    """
    billing_data = {
        "id": 1,
        "user_id": user_id,
        "corporate_id": corporate_id,
        "billing_name": "John Doe",
        "street": "123 Billing Lane",
        "city": "Billing City",
        "country": "Billing Country",
        "postal_code": "00100",
        "state": "Billing State"
    }

    insert_billing_query = text("""
        INSERT INTO billing_details (id, user_id, corporate_id, billing_name, street, city, country, postal_code, state)
        VALUES (:id, :user_id, :corporate_id, :billing_name, :street, :city, :country, :postal_code, :state)
    """)



    await session.execute(insert_billing_query, billing_data)
    await session.commit()
    return billing_data


#seed wallet for a user or corporate
async def seed_wallet(session, user_id=None, corporate_id=None):
    """
    Seed wallet details for a user or corporate.
    """
    wallet_data = {
        "id": 1,
        "user_id": user_id,
        "corporate_id": corporate_id,
        "balance": 1000
    }

    insert_wallet_query = text("""
        INSERT INTO wallets (id, user_id, corporate_id, balance)
        VALUES (:id, :user_id, :corporate_id, :balance)
    """)

    await session.execute(insert_wallet_query, wallet_data)

    await session.commit()
    return wallet_data

#seed payment method for a user or corporate
async def seed_payment_method(session, user_id=None, corporate_id=None):
    """
    Seed payment method details for a user or corporate.
    """
    payment_method_data = {
        "id": 1,
        "user_id": user_id,
        "corporate_id": corporate_id,
        "address": "123 Payment Lane, Payment City",
        "method_name": "visa",
        "payment_details": "1234567890",
        "status": "active"
    }

    insert_payment_method_query = text("""
        INSERT INTO payment_methods (id, user_id, corporate_id, address, method_name, payment_details, status)
        VALUES (:id, :user_id, :corporate_id, :address, :method_name, :payment_details, :status)
    """)

    await session.execute(insert_payment_method_query, payment_method_data)
    await session.commit()
    return payment_method_data

async def insert_mock_corporate_and_user(session_instance):
    """
    Inserts a mock corporate and a corporate admin user into the database for testing.
    """
    # Seed roles
    await seed_roles_locally(session_instance)

    # Insert mock corporate entity
    corporate_data = {
        "id": 13,
        "corporate_name": "Corporate Examplew Ltd",
        "corporate_address": "123 Corporate Lane, Corporate City",
        "industry": "Technology",
        "verification_status": VerificationStatus.PENDING.value
    }
    insert_corporate_query = text("""
        INSERT INTO corporates (id, corporate_name, corporate_address, industry, verification_status)
        VALUES (:id, :corporate_name, :corporate_address, :industry, :verification_status)
    """)
    await session_instance.execute(insert_corporate_query, corporate_data)

    # Fetch the corporate admin role
    role_query = text("SELECT id FROM roles WHERE role_name = :role_name")
    role_id = (await session_instance.execute(role_query, {"role_name": UserRole.CORPORATE_ADMIN.value})).scalar()

    # Insert mock corporate admin
    new_user = {
        "id": 152,
        "fname": "Admin",
        "lname": "Corporate",
        "email": "admin@corporate.com",
        "password_hash": hash_password("securepassword123"),
        "role_id": role_id,
        "verified": True,
        "is_blocked": False,
        "corporate_id": 13
    }

    insert_user_query = text("""
        INSERT INTO users (id, fname, lname, email, password_hash, role_id, verified, is_blocked, corporate_id)
        VALUES (:id, :fname, :lname, :email, :password_hash, :role_id, :verified, :is_blocked, :corporate_id)
    """)
    await session_instance.execute(insert_user_query, new_user)
    await session_instance.commit()
    
    return new_user["id"]

async def insert_mock_admin_user(session_instance):
    """
    Inserts a mock admin user into the database for testing.
    """
    # Seed roles
    await seed_roles_locally(session_instance)

    # Fetch the admin role
    role_query = text("SELECT id FROM roles WHERE role_name = :role_name")
    role_id = (await session_instance.execute(role_query, {"role_name": UserRole.ADMIN.value})).scalar()

    # Insert mock admin user
    new_user = {
        "id": 12345,
        "fname": "Super",
        "lname": "Admin",
        "email": "admin@example.com",
        "password_hash": hash_password("securepassword123"),
        "role_id": role_id,
        "verified": True
    }

    insert_user_query = text("""
        INSERT INTO users (id, fname, lname, email, password_hash, role_id, verified)
        VALUES (:id, :fname, :lname, :email, :password_hash, :role_id, :verified)
    """)
    await session_instance.execute(insert_user_query, new_user)
    await session_instance.commit()