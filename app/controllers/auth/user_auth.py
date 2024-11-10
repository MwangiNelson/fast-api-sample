import random
import string
from datetime import datetime, timezone, timedelta

from decouple import config
from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Dict
from jose import jwt, JWTError


from app.models.kyc_document import DocumentType
from app.models.role import Role
from app.models.user import User
from app.repositories.kyc_repository import KycRepo
from app.utils.auth.refresh_token_utils import validate_refresh_token

from ...config import db, commit_rollback, REFRESH_TOKEN_VALIDITY, SECRET_KEY

from ...helpers.logging_config import get_logger
from ...helpers.send_email import (
    send_confirmation_email,
    send_reset_code_email,
    
)
from ...models.corporate import Corporate, VerificationStatus
from ...models.subscription import SubscriptionStatus
from ...repositories.auth_repository import JWTRepository, refresh_token
from ...repositories.corporate_repository import CorporateRepo
from ...repositories.user_repository import UserRepo
from ...repositories.subscription_repository import SubscriptionRepo
from ...schemas import (
    BaseUserDataSchema,
    LoginResponseSchema,
    LoginSchema,
    RegisterUser,
    ResetCodeSchema,
    ResetPasswordSchema,
    UserRole,
    EmailVerificationSchema,
     UpdatePasswordSchema
)
from decouple import config
from ...utils.auth.hashing import hash_password, verify_password
from ...utils.auth.user_utils import validate_email, fetch_role_by_name, create_new_user

logger = get_logger(__name__)

async def register_user(
    request: RegisterUser,
    is_corporate_admin: bool = False,
) -> BaseUserDataSchema:
    """
    Registers a user, either as a regular user or as a corporate admin.

    Args:
        request (RegisterUser): User registration data.
        is_corporate_admin (bool): Flag to determine if the user is a corporate admin.

    Returns:
        BaseUserDataSchema: The registered user data.
    """
    try:
        # Validate email format and check if it's disposable
        if not await validate_email(request.email):
            logger.error(f"Invalid email detected: {request.email}")
            raise HTTPException(status_code=400, detail="Invalid email format")
        
        # If registering as a corporate admin, ensure company details are provided
        if is_corporate_admin:
            if not request.company_name or not request.company_address:
                logger.error("Company name and address are required for corporate admin registration.")
                raise HTTPException(status_code=400, detail="Company name and address are required for corporate admin registration.")
            
            # Create the corporate entry before creating the user
            new_corporate = Corporate(
                corporate_name=request.company_name,
                corporate_address=request.company_address,
                industry=request.industry,
                verification_status=VerificationStatus.PENDING
            )
            await CorporateRepo.create(new_corporate)
            corporate_id = new_corporate.id  # Store the new corporate ID for user association
        
        # Determine the role based on the is_corporate_admin flag
        role = await fetch_role_by_name(
            UserRole.CORPORATE_ADMIN.value if is_corporate_admin else UserRole.REGULAR_USER.value,
            db
        )

        if not role:
            raise HTTPException(status_code=400, detail="User role not found. Please seed the roles.")

                # Create the new user with the associated corporate ID if applicable
        new_user = create_new_user(
            fname=request.fname,
            lname=request.lname,
            email=request.email,
            password=request.password,
            role_id=role.id,
            corporate_id=corporate_id if is_corporate_admin else None,
        )

        # Save the new user
        await UserRepo.create(new_user)

        # Prepare response data for the user
        user_data = BaseUserDataSchema(
            id=new_user.id,
            fname=new_user.fname,
            lname=new_user.lname,
            email=new_user.email,
            created_at=new_user.created_at,
            updated_at=new_user.updated_at,
            is_blocked=new_user.is_blocked,
            verified=new_user.verified,
            role=UserRole.CORPORATE_ADMIN.value if is_corporate_admin else UserRole.REGULAR_USER.value,
            corporate_id=new_user.corporate_id,
            company_name=request.company_name if is_corporate_admin else None,
        )

        # Attempt to send confirmation email
        try:
            await send_confirmation_email(new_user)
            user_data.email_sent = True
        except Exception as email_error:
            logger.error(f"Failed to send confirmation email: {email_error}")
            # Add a warning to the response instead of raising an exception
            user_data.email_sent = False

        return user_data
    
    except SQLAlchemyError as e:
        logger.error(f"Database error: {e}")
        raise HTTPException(status_code=500, detail="A database error occurred during registration.")
    except HTTPException as e:
        await commit_rollback()
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        await commit_rollback()
        logger.error(f"Error during registration: {e}")
        raise HTTPException(status_code=500, detail="Registration failed due to an internal error.")


async def login_user(request: LoginSchema) -> LoginResponseSchema:
    """
    Authenticates a user, generates token, retrieves KYC information, and subscriptions.

    Args:
        request (LoginSchema): The login request containing the user's email and password.

    Returns:
        LoginResponseSchema: Contains the user's authentication token, role, corporate ID, 
        and active subscriptions if the login is successful, along with KYC details.
    """
    try:
        # Authenticate the user
        user = await authenticate_user(request)
        # Generate user token
        user_role = await UserRepo.get_role_by_id(user.role_id)
        token = generate_token(user, user_role)
        refresh_token = JWTRepository().generate_refresh_token(user.id)

        current_time = datetime.now(timezone.utc)
        refresh_token_expires = current_time + timedelta(days=2)

        # refresh_token_expires = current_time + timedelta(hours=24)

        await UserRepo.update(user.id, refresh_token=refresh_token, refresh_token_expires=refresh_token_expires)
        

        if user_role.role_name == UserRole.ADMIN.value:
            subscription_details = []
            return LoginResponseSchema(
                token=token,
                refresh_token=refresh_token,
                user_role=user_role.role_name,
                corporate_id=user.corporate_id if user.corporate_id else None,
                subscriptions=subscription_details,
                kyc_uploaded=None,
                missing_documents=None
            )
        # Get user's KYC status
        kyc_status = await get_kyc_status(user, db)

        # Fetch active subscriptions
        subscription_details = await fetch_active_subscriptions(user.id)

        # Prepare response
        return LoginResponseSchema(
            token=token,
            refresh_token=refresh_token,
            user_role=user_role.role_name,
            corporate_id=user.corporate_id if user.corporate_id else None,
            subscriptions=subscription_details,
            kyc_uploaded=kyc_status["kyc_uploaded"] if kyc_status["kyc_uploaded"] is not None else None,
            missing_documents=kyc_status["missing_documents"] if kyc_status["missing_documents"] else None
        )

    except HTTPException as e:
        logger.error(f"HTTP error occurred during login: {e.detail}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        logger.error(f"Unexpected error during login: {e}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred during login.")


async def refresh_token(refresh_token: str) -> dict:
    try:
        jwt_repo = JWTRepository(token=refresh_token)
        payload = jwt_repo.decode_token()
        user_id = payload.get("user_id")
        user = await UserRepo.get_by_id(user_id)

        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        # Use the utility function for validation
        await validate_refresh_token(user, refresh_token)

        user_role = await UserRepo.get_role_by_id(user.role_id)
        token = generate_token(user, user_role)
        return {"token": token}
    
    except JWTError as e:
        logger.error(f"JWT error: {e}")
        raise HTTPException(status_code=401, detail="Invalid token.")
    except HTTPException as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred.")

# async def refresh_token(refresh_token: str) -> dict:
#     """
#     Refreshes the user's JWT token using the refresh token.

#     Args:
#         refresh_token (str): The user's refresh token.

#     Returns:
#         dict: A dictionary containing the new JWT token.
#     """
#     try:
#         # Initialize the JWTRepository with the refresh token
#         jwt_repo = JWTRepository(token=refresh_token)
        
#         # Decode the JWT refresh token
#         payload = jwt_repo.decode_token()

#         user_id = payload.get("user_id")
        
#         # Retrieve the user from the database
#         user = await UserRepo.get_by_id(user_id)

#         if not user:
#             raise HTTPException(status_code=404, detail="User not found.")

#         if user.refresh_token != refresh_token:
#             raise HTTPException(status_code=401, detail="Invalid refresh token.")

#                 # Ensure current_time is offset-aware
#         current_time = datetime.now(timezone.utc)

#         # Convert naive datetime to offset-aware
#         if user.refresh_token_expires.tzinfo is None:
#             refresh_token_expires = user.refresh_token_expires.replace(tzinfo=timezone.utc)
#         else:
#             user_refresh_token_expires = user.refresh_token_expires

#         if refresh_token_expires < current_time:
#             raise HTTPException(status_code=400, detail="Reset code has expired. Please request a new one.")
#         # Get user role and generate a new token
#         user_role = await UserRepo.get_role_by_id(user.role_id)
#         token = generate_token(user, user_role)
#         return {"token": token}
    
#     except JWTError as e:
#         logger.error(f"JWT error: {e}")
#         raise HTTPException(status_code=401, detail="Invalid token.")
#     except HTTPException as e:
#         logger.error(f"HTTP error: {e}")
#         raise HTTPException(status_code=e.status_code, detail=e.detail)
#     except Exception as e:
#         logger.error(f"An unexpected error occurred: {e}")
#         raise HTTPException(status_code=500, detail="An unexpected error occurred.")

    
async def reset_code(request: ResetCodeSchema) -> dict:
    """
    Reset code route to send a reset code to the user's email.
    This route uses the forgot_password function from the auth controller to handle the reset code process.

    Args:
        request (ResetCodeSchema): A validated user schema from the request body.

    Returns:
        dict: A message indicating the status of the reset code process.
    """
    try:
        user = await UserRepo.get_by_email(request.email)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        if not user.verified:
            raise HTTPException(status_code=401, detail="User account not verified.")
        
        current_time = datetime.now(timezone.utc)
        expire_date = current_time + timedelta(hours=6)
        reset_code = ''.join(random.choices(string.ascii_letters + string.digits, k=6))
        user.reset_code = reset_code
        user.reset_code_expires = expire_date
        await commit_rollback()

        # Send the reset code to the user's email
        await send_reset_code_email(user)
        return {"message": "Reset code sent successfully."}
    except SQLAlchemyError as e:
        logger.error(f"Database error: {e}")
        raise HTTPException(status_code=500, detail=f"The following error occurred: {e}")
    
    except HTTPException as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {e}")
    

async def reset_password(request: ResetPasswordSchema) -> dict:
    """
    Reset password route to reset the user's password.
    This route uses the reset_password function from the auth controller to handle the password reset process.

    Args:

        user (ResetPasswordSchema): A validated user schema from the request body.
                                    with email, reset_code, and new_password fields.

    Returns:
        dict: A message indicating the status of the password reset process.
    """
    try:
        user = await UserRepo.get_by_email(request.email)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        if not user.verified:
            raise HTTPException(status_code=401, detail="User account not verified.")

        if user.reset_code != request.reset_code:
            raise HTTPException(status_code=400, detail="Invalid reset code.")
        
        # Ensure current_time is offset-aware
        current_time = datetime.now(timezone.utc)

        # Convert naive datetime to offset-aware
        if user.reset_code_expires.tzinfo is None:
            user_reset_code_expires = user.reset_code_expires.replace(tzinfo=timezone.utc)
        else:
            user_reset_code_expires = user.reset_code_expires

        if user_reset_code_expires < current_time:
            raise HTTPException(status_code=400, detail="Reset code has expired. Please request a new one.")

        password = hash_password(request.new_password)
        await UserRepo.update_password(user, password)
        return {"message": "Password reset successful."}
    except SQLAlchemyError as e:
        logger.error(f"Database error: {e}")
        raise HTTPException(status_code=500, detail=f"The following error occurred: {e}")
    except HTTPException as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {e}")
    

async def verify_email(request: EmailVerificationSchema) -> Dict[str, str]:
    """
    Verifies the user's email and assigns a free subscription if applicable.
    Corporate admins are not assigned a free subscription.

    Args:
        request (EmailVerificationSchema): Validated schema containing user_id and reset_code.

    Returns:
        Dict[str, str]: A message indicating the success of the email verification.

    Raises:
        HTTPException: Raised in case of user not found, invalid reset code, code expiration, 
        subscription errors, or unexpected issues.
    """
    try:
        # Fetch the user by email
        user = await UserRepo.get_by_email(request.email)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")

        # Validate the reset code and check expiration
        _validate_reset_code(user.reset_code, request.reset_code)
        _check_code_expiration(user.reset_code_expires)

        # Check if the user is already verified
        if user.verified:
            raise HTTPException(status_code=400, detail="User already verified.")

        # Verify the user's email
        verify = await UserRepo.verify_user(user)
        if not verify:
            logger.info(f"An Error occured while verifying the user")
            raise HTTPException(status_code=500, detail="Email verification failed. Please try again.")
        
        logger.info(f"Verified user successfully")
        
        # Check if the user is a regular user (not associated with a corporate)
        if user.corporate_id is None:
            logger.info(f"Regular user {user.email} verified. Assigning free subscription.")
            # Assign a free subscription to the user
            subscription = await SubscriptionRepo.assign_free_subscription(user.id)
            if not subscription:
                raise HTTPException(status_code=500, detail="Free subscription assignment failed.")
        else:
            logger.info(f"Corporate admin {user.email} verified. No subscription assigned.")

    except HTTPException as e:
        logger.error(f"HTTP error: {e.detail}")
        raise
    except SQLAlchemyError as e:
        logger.error(f"Database error: {e}")
        raise HTTPException(status_code=500, detail="A database error occurred.")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise HTTPException(status_code=500, detail="An unexpected error occurred.")

async def update_password(request: UpdatePasswordSchema) -> dict:
    """
    Update the user's password with the old password. This route is authenticated.

    Args:
        request (UpdatePasswordSchema): A validated user schema from the request body.

    Returns:
        dict: A message indicating the status of the password update process.
    """
    try:
        user = await UserRepo.get_by_id(request.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found.")
        
        if not verify_password(request.old_password, user.password_hash):
            raise HTTPException(status_code=401, detail="Invalid old password.")

        password = hash_password(request.new_password)
        await UserRepo.update_password(user, password)
        
        return {"message": "Password updated successfully."}
    except SQLAlchemyError as e:
        logger.error(f"Database error: {e}")
        raise HTTPException(status_code=500, detail=f"The following error occurred: {e}")
    except HTTPException as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {e}")

async def resend_email_verification(Email: str) -> dict:
    """
    controller to Resend the email verification link to the user.
    -check if the user exists
    -check if the user is already verified
    -update the reset_code and reset_code_expires
    -send the confirmation email

    Args:
        Email (str): The email address of the user.

    Returns:
        dict: A message indicating the status of the email resend process.
    """
    try:
        user = await UserRepo.get_by_email(Email)

        if not user:
            raise HTTPException(status_code=404, detail="User not found.")
        
        if user.verified:
            raise HTTPException(status_code=400, detail="User already verified.")
        
        #update the reset_code and reset_code_expires
        reset_code = ''.join(random.choices(string.ascii_letters + string.digits, k=9))
        await UserRepo.update_reset_code(user, reset_code)
        
        await send_confirmation_email(user)
        return {"message": "Confirmation email sent successfully."}
    except SQLAlchemyError as e:
        logger.error(f"Database error: {e}")
        raise HTTPException(status_code=500, detail=f"The following error occurred: {e}")
    except HTTPException as e:
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {e}")

def _validate_reset_code(stored_code: str, provided_code: str) -> None:
    """Validate that the provided reset code matches the stored reset code."""
    if stored_code != provided_code:
        raise HTTPException(status_code=400, detail="Invalid verification code.")


def _check_code_expiration(reset_code_expires: datetime) -> None:
    """Check if the reset code has expired based on the current time."""
    current_time = datetime.now(timezone.utc)
    expiration_time = reset_code_expires.replace(tzinfo=timezone.utc)

    logger.info(f"Current time: {current_time}, Expiration time: {expiration_time}")

    if expiration_time < current_time:
        raise HTTPException(status_code=400, detail="Verification code has expired. Please request a new one.")
        return

async def authenticate_user(request: LoginSchema) -> User:
    """
    Authenticates a user by verifying email and password.

    Args:
        request (LoginSchema): The login request containing the user's email and password.

    Returns:
        User: The authenticated user.

    Raises:
        HTTPException: If authentication fails.
    """
    user = await UserRepo.get_by_email(request.email)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
        
    if user.is_blocked:
        raise HTTPException(
            status_code=403,
            detail="User account is blocked.",
        )

    if not user.verified:
        # Determines role type based on user's role and corporate status 
        # To inform the client on which verification process the user requires
        if user.role.role_name == UserRole.CORPORATE_ADMIN.value and user.corporate_id:
            role_type = "IND"  # Corporate Admins will get individual verification
        else:
            role_type = "CRP" if user.corporate_id else "IND"

        logger.error(f"User {user} is not verified. Role type: {role_type}")

        # Raises HTTPException with the role type instead of specific role
        raise HTTPException(
            status_code=401,
            detail={
                "message": "User account not verified.",
                "role_type": role_type
            }
        )

    if not verify_password(request.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    return user

def generate_token(user: User, user_role: Role) -> str:
    """
    Generates a JWT token for the authenticated user.

    Args:
        user (User): The authenticated user.
        user_role (Role): The role of the user.

    Returns:
        str: The generated JWT token.
    """
    return JWTRepository(data={
        'email': user.email, 
        'user_id': user.id, 
        'user_role': user_role.role_name,
        "corporate_id": user.corporate_id
    }).generate_token()


def generate_refresh_token(self, user_id: int) -> str:
    """
    Generates and saves a refresh token in the database.
    """
    refresh_data = {"user_id": user_id, "token_type": "refresh"}
    refresh_data["exp"] = datetime.utcnow() + timedelta(days=REFRESH_TOKEN_VALIDITY)
    refresh_token = jwt.encode(refresh_data, SECRET_KEY, algorithm='HS256')

    # Save refresh token to the database (or update existing)
    return refresh_token


async def fetch_active_subscriptions(user_id: int) -> list:
    """
    Fetches active subscriptions for the given user.

    Args:
        user_id (int): The ID of the user.

    Returns:
        list: A list of active subscriptions.
    """
    all_subscriptions = await UserRepo.get_subscriptions(user_id)
    active_subscriptions = [
        {
            "type": sub.subscription_type.name,
            "start_date": sub.start_date.isoformat(),
            "end_date": sub.end_date.isoformat() if sub.end_date else None,
            "status": sub.status.value
        }
        for sub in all_subscriptions if sub.status == SubscriptionStatus.ACTIVE
    ]
    return active_subscriptions if active_subscriptions else []

async def get_kyc_status(user: User, db: AsyncSession) -> dict:
    """
    Determines the KYC status for the user, including missing documents.

    Args:
        user (User): The user object for which KYC status is being determined.
        session (AsyncSession): The database session for executing the queries.

    Returns:
        dict: Dictionary containing `kyc_uploaded` status and list of `missing_documents`.
    """
    missing_documents = []
    kyc_uploaded = True  # Assume all documents are uploaded until checked otherwise

    if user.corporate_id:
        # Corporate KYC requirements
        required_documents = [
            DocumentType.CERTIFICATE_OF_INCORPORATION,
            DocumentType.COMPANY_PIN,
            DocumentType.COMPANY_ADDRESS
        ]
        uploaded_docs = await KycRepo.get_documents_by_corporate_id(user.corporate_id, db)
    else:
        # Individual KYC requirements
        required_documents = [
            DocumentType.IDENTITY_DOCUMENT,
            DocumentType.INDIVIDUAL_PIN,
            DocumentType.ADDRESS_PROOF
        ]
        uploaded_docs = await KycRepo.get_documents_by_user_id(user.id, db)

    uploaded_types = {doc.document_type for doc in uploaded_docs}
    missing_documents = [doc_type.value for doc_type in required_documents if doc_type not in uploaded_types]
    kyc_uploaded = len(missing_documents) == 0

    return {
        "kyc_uploaded": kyc_uploaded,
        "missing_documents": missing_documents
    }
