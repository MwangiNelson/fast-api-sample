import pytest
from unittest.mock import patch

from sqlalchemy import text
from app.models.kyc_document import KycDocument, DocumentStatus, DocumentType
from app.models.corporate import VerificationStatus, Corporate
from httpx import AsyncClient
from app.helpers.logging_config import get_logger
from app.main import app
from app.repositories.kyc_repository import KycRepo
from app.repositories.corporate_repository import CorporateRepo
from app.utils.seeders.role_seeder import seed_roles

logger = get_logger(__name__)

@pytest.mark.asyncio
async def test_update_kyc_document_status_success(mock_jwt_bearer, create_corporate, create_user, mocker, session):
    """
    Test successful KYC document status update and verify corporate verification status only after all documents are approved.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Create a corporate entity
        corporate_id = await create_corporate(session_instance)

        # Create an admin user for the corporate
        await create_user(session_instance, role_name="CorporateAdmin", corporate=True, corporate_id=corporate_id)

        # Create multiple mock KYC documents for the corporate
        kyc_documents = [
            KycDocument(
                corporate_id=corporate_id,
                document_type=DocumentType.COMPANY_PIN,
                file_path='dummy+path1',
                status=DocumentStatus.PENDING,
                uploaded_by_user_id=1
            ),
            KycDocument(
                corporate_id=corporate_id,
                document_type=DocumentType.COMPANY_ADDRESS,
                file_path='dummy+path2',
                status=DocumentStatus.PENDING,
                uploaded_by_user_id=1
            ),
            KycDocument(
                corporate_id=corporate_id,
                document_type=DocumentType.CERTIFICATE_OF_INCORPORATION,
                file_path='dummy+path3',
                status=DocumentStatus.PENDING,
                uploaded_by_user_id=1
            )
        ]

        # Insert the KYC documents into the database
        created_kyc_documents = []
        for kyc_document in kyc_documents:
            created_document = await KycRepo.create(kyc_document)
            created_kyc_documents.append(created_document)

        # Mock CorporateRepo.get_by_id to return the corporate instance for consistent testing
        corporate = Corporate(
            id=corporate_id,
            corporate_name="Test Corporate",
            corporate_address="123 Corporate Lane",
            verification_status=VerificationStatus.PENDING,
            industry="Tech"
        )
        mocker.patch('app.repositories.corporate_repository.CorporateRepo.get_by_id', return_value=corporate)

        # Use the route to update the KYC document statuses one by one to APPROVED
        async with AsyncClient(app=app, base_url="http://test") as ac:
            for i, kyc_document in enumerate(created_kyc_documents):
                response = await ac.patch(
                    f"/admin/kyc_document/{kyc_document.id}/update_status",
                    params={"new_status": DocumentStatus.APPROVED.value}
                )
                response_json = response.json()

                # Verify the response is correct
                assert response.status_code == 200, f"Expected 200 OK, got {response.status_code}"
                assert response_json['status'] == 'success'
                assert response_json['message'] == 'KYC document status updated successfully.'

                # Fetch the corporate status after each document update
                # Only after the last document should the corporate status be updated to APPROVED
                # Fetch the corporate status after each document update
                updated_corporate = await session_instance.execute(
                    text("SELECT * FROM corporates WHERE id = :corporate_id"),
                    {"corporate_id": corporate_id}
                )
                updated_corporate = updated_corporate.fetchone()

                # Ensure we get an actual corporate row and assert status
                assert updated_corporate is not None, f"Corporate with ID {corporate_id} should exist."

                # Extract the verification_status from the tuple (assuming it's the third column in the result)
                verification_status = VerificationStatus(updated_corporate[2])

                logger.info(f"Updated corporate verification status after document {i + 1}: {verification_status}")

                if i < len(created_kyc_documents) - 1:
                    # For the first two updates, the corporate status should still be PENDING
                    assert updated_corporate.verification_status == VerificationStatus.PENDING, (
                        f"Expected PENDING, got {updated_corporate.verification_status} after updating {i + 1} documents."
                    )
                else:
                    # After the last document is approved, the corporate should be APPROVED
                    assert updated_corporate.verification_status == VerificationStatus.APPROVED, (
                        f"Expected APPROVED, got {updated_corporate.verification_status} after all documents were approved."
                    )



# @pytest.mark.asyncio
# async def test_update_kyc_document_status_unauthorized(create_corporate, create_user, session):
#     """
#     Test unauthorized user trying to update KYC document status.
#     """
#     async for session_instance in session:
#         # Create a corporate entity
#         corporate_id = await create_corporate(session_instance)

#         # Create a regular user (not an admin)
#         await create_user(session_instance, role_name="RegularUser")

#         async with AsyncClient(app=app, base_url="http://test") as ac:
#             response = await ac.patch(
#                 f"/admin/kyc_document/1/update_status",
#                 params={"new_status": DocumentStatus.REJECTED.value}
#             )

#         # Verify that the request is forbidden
#         assert response.status_code == 403, f"Expected 403 Forbidden, got {response.status_code}"


# @pytest.mark.asyncio
# async def test_update_kyc_document_status_invalid_status(create_corporate, create_user, session):
#     """
#     Test updating a KYC document with an invalid status.
#     """
#     async for session_instance in session:
#         # Create a corporate entity
#         corporate_id = await create_corporate(session_instance)

#         # Create a corporate admin user
#         await create_user(session_instance, role_name="CorporateAdmin", corporate=True, corporate_id=corporate_id)

#         # Create a mock KYC document for the corporate
#         kyc_document = await KycRepo.create(
#             corporate_id=corporate_id, uploaded_by_user_id=1, document_type="IDENTITY_DOCUMENT", status=DocumentStatus.PENDING
#         )

#         async with AsyncClient(app=app, base_url="http://test") as ac:
#             response = await ac.patch(
#                 f"/admin/kyc_document/{kyc_document.id}/update_status",
#                 params={"new_status": "INVALID_STATUS"}  # Invalid status to trigger error
#             )

#         # Verify that the response returns a validation error
#         assert response.status_code == 422, f"Expected 422 Unprocessable Entity, got {response.status_code}"


# @pytest.mark.asyncio
# async def test_update_non_existent_kyc_document(create_corporate, create_user, mocker, session):
#     """
#     Test updating a non-existent KYC document.
#     """
#     async for session_instance in session:
#         # Create a corporate entity
#         corporate_id = await create_corporate(session_instance)

#         # Create a corporate admin user
#         await create_user(session_instance, role_name="CorporateAdmin", corporate=True, corporate_id=corporate_id)

#         # Mock KycRepo.get_by_id to return None, simulating a non-existent document
#         mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=None)

#         async with AsyncClient(app=app, base_url="http://test") as ac:
#             response = await ac.patch(
#                 "/admin/kyc_document/999/update_status",
#                 params={"new_status": DocumentStatus.REJECTED.value}  # Attempt to update a non-existent document
#             )

#         # Verify that the response returns a 404 error
#         assert response.status_code == 404, f"Expected 404 Not Found, got {response.status_code}"


# @pytest.mark.asyncio
# async def test_update_kyc_document_corporate_not_found(create_corporate, create_user, mocker, session):
#     """
#     Test KYC document update when the corporate entity is not found.
#     """
#     async for session_instance in session:
#         # Create a corporate entity
#         corporate_id = await create_corporate(session_instance)

#         # Create a corporate admin user
#         await create_user(session_instance, role_name="CorporateAdmin", corporate=True, corporate_id=corporate_id)

#         # Create a mock KYC document for the corporate
#         kyc_document = await KycRepo.create(
#             corporate_id=corporate_id, uploaded_by_user_id=1, document_type="IDENTITY_DOCUMENT", status=DocumentStatus.PENDING
#         )

#         # Mock CorporateRepo.get_by_id to return None, simulating the corporate not found
#         mocker.patch('app.repositories.corporate_repository.CorporateRepo.get_by_id', return_value=None)

#         async with AsyncClient(app=app, base_url="http://test") as ac:
#             response = await ac.patch(
#                 f"/admin/kyc_document/{kyc_document.id}/update_status",
#                 params={"new_status": DocumentStatus.APPROVED.value}
#             )

#         # Verify that the response returns a 404 error for corporate not found
#         assert response.status_code == 404, f"Expected 404 Not Found, got {response.status_code}"
