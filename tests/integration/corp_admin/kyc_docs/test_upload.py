from unittest.mock import AsyncMock
from app.models.kyc_document import DocumentType, KycDocument
from app.schemas import TokenDataSchema, UserRole
import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import UploadFile
import io
from app.main import app
from tests.integration.test_utils import insert_mock_corporate_and_user
from app.schemas import TokenDataSchema
from app.models.user import User
from app.models.kyc_document import KycDocument
from app.models.corporate import Corporate
from app.models.role import Role


@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_upload_invalid_document_type(override_get_current_user, mocker, session):
    """
    Test KYC document upload with invalid document type.
    """
    async for session_instance in session:
        try:
            # Set up the database with required records
            await insert_mock_corporate_and_user(session_instance)
            mocker.patch('app.repositories.user_repository.db.session', session_instance)

            test_file = UploadFile(filename="test_kyc_document.pdf", file=io.BytesIO(b"Dummy content"))
            
            # Perform the request with an invalid document type
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post(
                    "/corporate-admin/kyc",
                    files={"file": ("test_kyc_document.pdf", test_file.file, "application/pdf")},
                    data={"document_type": "InvalidType"}  # Invalid document type
                )
            assert response.status_code == 422, f"Expected 422, got {response.status_code}"
        finally:
            await session_instance.rollback()
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_upload_missing_file(override_get_current_user, mocker, session):
    """
    Test KYC document upload without a file.
    """
    async for session_instance in session:
        try:
            # Set up the database with required records
            await insert_mock_corporate_and_user(session_instance)
            mocker.patch('app.repositories.user_repository.db.session', session_instance)

            # Perform the request without a file
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post(
                    "/corporate-admin/kyc",
                    data={"document_type": "Identity Document"}  # Missing file
                )
            assert response.status_code == 422, f"Expected 422, got {response.status_code}"
        finally:
            await session_instance.rollback()
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_upload_user_not_found(override_get_current_user, mocker, session):
    """
    Test KYC document upload when the user does not exist.
    """
    async for session_instance in session:
        try:
            mocker.patch('app.repositories.user_repository.db.session', session_instance)
            mocker.patch('app.repositories.user_repository.UserRepo.get_by_id', return_value=None)  # Simulate user not found

            test_file = UploadFile(filename="test_kyc_document.pdf", file=io.BytesIO(b"Dummy content"))

            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post(
                    "/corporate-admin/kyc",
                    files={"file": ("test_kyc_document.pdf", test_file.file, "application/pdf")},
                    data={"document_type": "Identity Document"}
                )

            assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        finally:
            await session_instance.rollback()
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_upload_corporate_not_found(override_get_current_user, mocker, session):
    """
    Test KYC document upload when the corporate entity does not exist.
    """
    async for session_instance in session:
        try:
            mocker.patch('app.repositories.user_repository.db.session', session_instance)
            mocker.patch('app.repositories.corporate_repository.CorporateRepo.get_by_id', return_value=None)  # Simulate corporate not found

            test_file = UploadFile(filename="test_kyc_document.pdf", file=io.BytesIO(b"Dummy content"))

            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post(
                    "/corporate-admin/kyc",
                    files={"file": ("test_kyc_document.pdf", test_file.file, "application/pdf")},
                    data={"document_type": "Identity Document"}
                )

            assert response.status_code == 404, f"Expected 404, got {response.status_code}"
        finally:
            await session_instance.rollback()
            await session_instance.close()



@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_replace_existing_document_with_overwrite(override_get_current_user, mocker, session):
    """
    Test KYC document replacement when the document exists and overwrite is True.
    """
    async for session_instance in session:
        try:
            # Set up the database with required records
            # Create role first
            role = Role(
                id=1,
                role_name="CORPORATE_ADMIN",
                permissions={"corporate_documents": ["upload_own"]}

            )
            session_instance.add(role)
            await session_instance.flush()

            # Create corporate
            corporate = Corporate(
                id=1,
                corporate_name="Test Corp",
                corporate_address="123 Test Street",
                industry="Technology",
                verification_status="PENDING"

            )
            session_instance.add(corporate)
            await session_instance.flush()

            # Create user
            user = User(
                id=12345,
                fname="Test",
                lname="User",
                email="test@example.com",
                password_hash="hashed_password",
                role_id=role.id,
                corporate_id=corporate.id
            )
            session_instance.add(user)
            await session_instance.flush()

            # Create existing KYC document
            existing_kyc = KycDocument(
                corporate_id=corporate.id,
                uploaded_by_user_id=user.id,
                document_type="IDENTITY_DOCUMENT",
                file_path="some/path/to/existing_document.pdf",
                status="PENDING"
            )
            session_instance.add(existing_kyc)
            await session_instance.commit()

            # Set up mocks
            mocker.patch('app.repositories.user_repository.db.session', session_instance)
            mocker.patch('app.repositories.user_repository.UserRepo.get_by_id', return_value=user)
            mocker.patch('app.repositories.corporate_repository.CorporateRepo.get_by_id', return_value=corporate)
            mocker.patch('app.repositories.kyc_repository.KycRepo.get_documents_by_corporate_id', 
                        return_value=[existing_kyc])

            # Mock file upload
            test_file = UploadFile(filename="new_test_kyc_document.pdf", file=io.BytesIO(b"New Dummy content"))
            mocker.patch('app.services.gcp_storage_service.GCPStorageService.save_file', 
                        return_value=f"https://storage.googleapis.com/bucket/{test_file.filename}")

            # Perform the request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
               response = await ac.post(
                    "/corporate-admin/kyc",
                    files={
                        "file": (
                            "new_test_kyc_document.pdf",
                            test_file.file,
                            "application/pdf"
                        )
                    },
                    data={
                        "document_type": DocumentType.IDENTITY_DOCUMENT.value,
                        "overwrite": "true"
                    }
                )


            # Assertions
            assert response.status_code == 201, f"Expected 201, got {response.status_code}"
            response_json = response.json()
            assert response_json["status"] == "success"
            assert "new_test_kyc_document.pdf" in response_json["data"]["file_url"]

        finally:
            # Cleanup
            await session_instance.rollback()
            await session_instance.close()


#test 500
@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_upload_blob_storage_failure(override_get_current_user, mocker, session):
    """
    Test KYC document upload when the file upload to Cloud Storage fails.
    """
    async for session_instance in session:

        try:
            # Set up the database with required records
            # Create role first
            role = Role(
                id=1,
                role_name="CORPORATE_ADMIN",
                permissions={"corporate_documents": ["upload_own"]}

            )
            session_instance.add(role)
            await session_instance.flush()

            # Create corporate
            corporate = Corporate(
                id=1,
                corporate_name="Test Corp",
                corporate_address="123 Test Street",
                industry="Technology",
                verification_status="PENDING"

            )
            session_instance.add(corporate)
            await session_instance.flush()

            # Create user
            user = User(
                id=12345,
                fname="Test",
                lname="User",
                email="test@example.com",
                password_hash="hashed_password",
                role_id=role.id,
                corporate_id=corporate.id
            )
            session_instance.add(user)
            await session_instance.flush()

            # Create existing KYC document
            existing_kyc = KycDocument(
                corporate_id=corporate.id,
                uploaded_by_user_id=user.id,
                document_type="IDENTITY_DOCUMENT",
                file_path="some/path/to/existing_document.pdf",
                status="PENDING"
            )
            session_instance.add(existing_kyc)
            await session_instance.commit()

            # Set up mocks
            mocker.patch('app.repositories.user_repository.db.session', session_instance)
            mocker.patch('app.repositories.user_repository.UserRepo.get_by_id', return_value=user)
            mocker.patch('app.repositories.corporate_repository.CorporateRepo.get_by_id', return_value=corporate)
            mocker.patch('app.repositories.kyc_repository.KycRepo.get_documents_by_corporate_id', return_value=[existing_kyc])

            # Mock file upload to fail
            test_file = UploadFile(filename="new_test_kyc_document.pdf", file=io.BytesIO(b"New Dummy content"))
            mocker.patch('app.services.gcp_storage_service.GCPStorageService.save_file', side_effect=Exception("Failed to upload file"))

            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.post(
                    "/corporate-admin/kyc",
                    files={
                        "file": (
                            "new_test_kyc_document.pdf",
                            test_file.file,
                            "application/pdf"
                        )
                    },
                    data={
                        "document_type": DocumentType.IDENTITY_DOCUMENT.value
                    }
                )

            assert response.status_code == 500, f"Expected 500, got {response.status_code}"
        finally:
            await session_instance.rollback()
            await session_instance.close()
