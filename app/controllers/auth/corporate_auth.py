from fastapi import HTTPException, status, UploadFile, File, UploadFile
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.exc import SQLAlchemyError, StatementError

from app.config import db
from app.models.user import User
from app.models.corporate import Corporate, VerificationStatus
from app.models.role import Role
from app.models.kyc_document import KycDocument, DocumentStatus
from app.repositories.corporate_repository import CorporateRepo
from app.repositories.user_repository import UserRepo
from app.schemas import RegisterCorporateAdmin
from app.helpers.send_email import send_confirmation_email
from app.utils.auth.hashing import hash_password
from app.config import commit_rollback
from app.schemas import UserRole, CorporateAdminDataSchema, BaseUserDataSchema, CorporateDataSchema
from app.helpers.logging_config import get_logger
from app.models.kyc_document import KycDocument
from app.config import db, commit_rollback
from app.utils.file_handler import save_file_to_blob
from app.utils.auth.user_utils import validate_email, fetch_role_by_name, create_new_user


logger = get_logger(__name__)


async def register_corporate_admin(admin_data: RegisterCorporateAdmin) -> CorporateAdminDataSchema:
                                    # kyc_files: list[UploadFile] = File(...)):
    """
    Registers a corporate admin and their company.

    Args:
        admin_data (RegisterCorporateAdmin): Data required to register the corporate admin.
        kyc_files (list[UploadFile]): List of KYC documents uploaded during registration.

    Returns:
        User: The registered corporate admin user.
    """
    try:
        # Validate email format and check if it exists
        await validate_email(admin_data.email, db)

        # Create the corporate entity
        new_corporate = Corporate(
            corporate_name=admin_data.company_name,
            corporate_address=admin_data.company_address,
            industry=admin_data.industry,
            verification_status=VerificationStatus.PENDING
        )
        new_corporate = await CorporateRepo.create(new_corporate)

        # Fetch the CorporateAdmin role
        role = await fetch_role_by_name(UserRole.CORPORATE_ADMIN.value, db)

        # Create the new corporate admin user
        new_user = create_new_user(
            fname=admin_data.fname,
            lname=admin_data.lname,
            email=admin_data.email,
            password=admin_data.password,
            role_id=role.id,
            corporate_id=new_corporate.id
        )

        # Add the user to the session
        

        # Handle KYC document uploads
        # for kyc_file in kyc_files:
        #     try:
        #         file_path = await save_file_to_blob(kyc_file)  # Save the file using your Azure Blob storage handler
        #         new_kyc_document = KycDocument(
        #             corporate_id=new_corporate.id,
        #             document_type=kyc_file.filename,
        #             file_path=file_path,
        #             status=DocumentStatus.PENDING,
        #             uploaded_by_user_id=new_user.id
        #         )
        #         db.add(new_kyc_document)
        #     except Exception as e:
        #         logger.error(f"Error uploading KYC document '{kyc_file.filename}': {e}")
        #         raise HTTPException(status_code=500, detail=f"Error uploading KYC document '{kyc_file.filename}'")

        # Commit the transaction
        # Save the new user
        await UserRepo.create(new_user)

        # Send verification email
        # await send_confirmation_email(new_user.email, new_user.fname)

        # Serialize response with extended schema
        corporate_data = CorporateAdminDataSchema(
        user=BaseUserDataSchema(
            id=new_user.id,
            fname=new_user.fname,
            lname=new_user.lname,
            email=new_user.email,
            created_at=new_user.created_at,
            updated_at=new_user.updated_at,
            verified=new_user.verified,
            role=UserRole.CORPORATE_ADMIN.value,
            corporate_id=new_user.corporate_id
        ),
        corporate=CorporateDataSchema(
            id=new_corporate.id,
            company_name=new_corporate.corporate_name,
            company_address=new_corporate.corporate_address,
            industry=new_corporate.industry,
            verification_status=new_corporate.verification_status,
            created_at=new_corporate.created_at,
            updated_at=new_corporate.updated_at
        )
    )

        return corporate_data
    
    except SQLAlchemyError as e:
        logger.error(f"Database error: {e}")
        raise HTTPException(status_code =e.status_code, detail=e.detail)
    
    except StatementError as e:
        logger.error(f"Database statement error: {e}")
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=e.detail)
    
    # except ValidationError as e:
    #     logger.error(f"Validation error: {e}")
    #     print(dir(e))
    #     raise HTTPException(
    #         status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
    #         detail=e.errors()
    #     )
    
    except HTTPException as e:
        await commit_rollback()
        logger.error(f"HTTP error: {e}")
        raise HTTPException(status_code=e.status_code, detail=e.detail)

    except Exception as e:
        logger.error(f"Error registering corporate admin: {e}")
        raise
