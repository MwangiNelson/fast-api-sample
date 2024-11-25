from unittest.mock import AsyncMock
from app.models.kyc_document import KycDocument
import pytest
from httpx import AsyncClient, ASGITransport
from fastapi import HTTPException, UploadFile
import io
from app.main import app
from tests.integration.test_utils import insert_mock_corporate_and_user
from app.schemas import TokenDataSchema
from app.models.user import User
from app.models.kyc_document import KycDocument
from app.models.corporate import Corporate
from app.models.role import Role


@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_replace_document_via_put(override_get_current_user, mocker, session):
    """
    Test KYC document replacement via PUT request.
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

            # Mock the GCP file upload to allow overwrite
            mocker.patch('app.services.gcp_storage_service.GCPStorageService.save_file', return_value=f"https://storage.googleapis.com/bucket/updated_test_kyc_document.pdf")

            # Set up mocks
            mocker.patch('app.repositories.user_repository.db.session', session_instance)
            mocker.patch('app.repositories.user_repository.UserRepo.get_by_id', return_value=user)
            mocker.patch('app.repositories.corporate_repository.CorporateRepo.get_by_id', return_value=corporate)
            mocker.patch('app.repositories.kyc_repository.KycRepo.get_documents_by_corporate_id',
                            return_value=[existing_kyc])
            
            # Prepare the updated KYC document file
            test_file = UploadFile(filename="updated_test_kyc_document.pdf", file=io.BytesIO(b"Updated Dummy content"))

            # Perform the PUT request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.put(
                    f"/corporate-admin/kyc/{existing_kyc.id}",
                    files={"file": ("updated_test_kyc_document.pdf", test_file.file, "application/pdf")}
                )


            # Assert that it returns 200 for successful replacement
            assert response.status_code == 200
            response_json = response.json()
            assert response_json["status"] == "success"
            assert "updated_test_kyc_document.pdf" in response_json["data"]["file_url"]
        finally:
            await session_instance.close()


@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_replace_document_not_found(override_get_current_user, mocker, session):
    """
    Test trying to replace a non-existent KYC document returns 404.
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
            mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=None)

            # Prepare the updated KYC document file
            test_file = UploadFile(filename="updated_test_kyc_document.pdf", file=io.BytesIO(b"Updated Dummy content"))
            
            # Perform the PUT request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.put(
                     "/corporate-admin/kyc/999",  # Use non-existent document ID
                     files={"file": ("updated_test_kyc_document.pdf", test_file.file, "application/pdf")}
                     )
                
                # Assert that it returns a 404 for non-existent document
                # Assert that it returns a 404 for non-existent document
                assert response.status_code == 404 
                response_json = response.json()
                assert response_json["status"] == "error"
                assert "KYC document not found" in response_json["message"]
        finally:
            await session_instance.close()
        

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_replace_document_permission_denied(override_get_current_user, mocker, session):
    """
    Test trying to replace a KYC document uploaded by another user returns 403.
    """
    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        await insert_mock_corporate_and_user(session_instance)

        # Mock an existing document uploaded by a different user
        existing_document = KycDocument(
            id=1,
            document_type="Identity Document", 
            file_path="some/path/to/existing_document.pdf",
            uploaded_by_user_id=999  # A different user
        )
        mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=existing_document)

        test_file = UploadFile(filename="updated_test_kyc_document.pdf", file=io.BytesIO(b"Updated Dummy content"))

        try:
            # Perform the PUT request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.put(
                    "/corporate-admin/kyc/1",  # Use existing document ID
                    files={"file": ("updated_test_kyc_document.pdf", test_file.file, "application/pdf")}
                )

            # Assert that it returns a 403
            assert response.status_code == 403
            response_json = response.json()
            assert response_json["status"] == "error"
            assert "You do not have permission" in response_json["message"]
        finally:
            await session_instance.close()
@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_replace_document_permission_denied(override_get_current_user, mocker, session):
    """
    Test trying to replace a KYC document uploaded by another user returns 403.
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
                        # Create user
            user2 = User(
                id=123,
                fname="Tewst",
                lname="Uswer",
                email="twest@example.com",
                password_hash="hashedw_password",
                role_id=role.id,
                corporate_id=corporate.id
            )
            session_instance.add(user2)
            await session_instance.flush()

            # Create existing KYC document with different user ID
            existing_kyc = KycDocument(
                corporate_id=corporate.id,
                uploaded_by_user_id= user2.id,
                document_type="IDENTITY_DOCUMENT",
                file_path="some/path/to/existing_document.pdf",
                status="PENDING"
            )
            session_instance.add(existing_kyc)
            await session_instance.commit()

            # Set up mocks
            mocker.patch('app.repositories.user_repository.db.session', session_instance)
            mocker.patch('app.repositories.user_repository.UserRepo.get_by_id', return_value=user)
            mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=existing_kyc)

            test_file = UploadFile(filename="updated_test_kyc_document.pdf", file=io.BytesIO(b"Updated Dummy content"))

            # Perform the PUT request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.put(
                    f"/corporate-admin/kyc/{existing_kyc.id}",
                    files={"file": ("updated_test_kyc_document.pdf", test_file.file, "application/pdf")}
                )

            # Assert that it returns a 403
            assert response.status_code == 403
            response_json = response.json()
            assert response_json["status"] == "error"
            assert "You do not have permission" in response_json["message"]
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_replace_document_unsupported_file_type(override_get_current_user, mocker, session):
    """
    Test trying to replace a KYC document with an unsupported file type returns 400.
    """
    async for session_instance in session:
        try:
            # Set up the database with required records
            role = Role(
                id=1,
                role_name="CORPORATE_ADMIN",
                permissions={"corporate_documents": ["upload_own"]}
            )
            session_instance.add(role)
            await session_instance.flush()

            corporate = Corporate(
                id=1,
                corporate_name="Test Corp",
                corporate_address="123 Test Street",
                industry="Technology",
                verification_status="PENDING"
            )
            session_instance.add(corporate)
            await session_instance.flush()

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
            mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=existing_kyc)

            # Prepare a file with an unsupported file type
            test_file = UploadFile(filename="test_kyc_document.txt", file=io.BytesIO(b"Dummy content"))

            # Perform the PUT request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.put(
                    f"/corporate-admin/kyc/{existing_kyc.id}",
                    files={"file": ("test_kyc_document.txt", test_file.file, "text/plain")}
                )

            # Assert that it returns a 400 for unsupported file type
            assert response.status_code == 400
            response_json = response.json()
            assert response_json["status"] == "error"
            assert "Unsupported file type" in response_json["message"]
        finally:
            await session_instance.close()

@pytest.mark.asyncio(loop_scope='session')
async def test_kyc_replace_document_upload_failure(override_get_current_user, mocker, session):
    """
    Test KYC document replacement when the file upload to Cloud Storage fails.
    """
    async for session_instance in session:
        try:
            # Set up the database with required records
            role = Role(
                id=1,
                role_name="CORPORATE_ADMIN",
                permissions={"corporate_documents": ["upload_own"]}
            )
            session_instance.add(role)
            await session_instance.flush()

            corporate = Corporate(
                id=1,
                corporate_name="Test Corp",
                corporate_address="123 Test Street",
                industry="Technology",
                verification_status="PENDING"
            )
            session_instance.add(corporate)
            await session_instance.flush()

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
            mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=existing_kyc)

            # Mock the GCP file upload to simulate a failure
            mock_save_file = AsyncMock(side_effect=Exception("Blob storage error"))
            mocker.patch('app.services.gcp_storage_service.GCPStorageService.save_file', mock_save_file)

            test_file = UploadFile(filename="updated_test_kyc_document.pdf", file=io.BytesIO(b"Updated Dummy content"))

            # Perform the PUT request
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.put(
                    f"/corporate-admin/kyc/{existing_kyc.id}",
                    files={"file": ("updated_test_kyc_document.pdf", test_file.file, "application/pdf")}
                )

            # Assert that it returns a 500 error due to upload failure
            assert response.status_code == 500
            response_json = response.json()
            assert response_json["status"] == "error"
            assert "An error occurred during KYC upload" in response_json["message"]
        finally:
            await session_instance.close()

# @pytest.mark.asyncio(loop_scope='session')
# async def test_kyc_replace_document_upload_failure(override_get_current_user, mocker, session):
#     """
#     Test KYC document replacement when the file upload to Cloud Storage fails.
#     """
#     async for session_instance in session:
#         mocker.patch('app.repositories.user_repository.db.session', session_instance)
#         await insert_mock_corporate_and_user(session_instance)

#         # Mock the existing document
#         existing_document = KycDocument(
#             id=1,
#             document_type="Identity Document", 
#             file_path="some/path/to/existing_document.pdf",
#             uploaded_by_user_id=12345
#         )
#         mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=existing_document)

#         # Mock the GCP file upload to simulate a failure
#         mock_save_file_to_blob = AsyncMock(side_effect=Exception("Blob storage error"))
#         mocker.patch('app.services.gcp_storage_service.GCPStorageService.save_file', mock_save_file_to_blob)

#         test_file = UploadFile(filename="updated_test_kyc_document.pdf", file=io.BytesIO(b"Updated Dummy content"))

#         try:
#             # Perform the PUT request
#             async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
#                 response = await ac.put(
#                     f"/corporate-admin/kyc/1",  # Use valid document ID
#                     files={"file": ("updated_test_kyc_document.pdf", test_file.file, "application/pdf")}
#                 )

#             # Assert that it returns a 500 error due to upload failure
#             assert response.status_code == 500
#             response_json = response.json()
#             assert response_json["status"] == "error"
#             assert "An error occurred during KYC upload" in response_json["message"]
#         finally:
#             await session_instance.close()

# @pytest.mark.asyncio(loop_scope='session')
# async def test_kyc_replace_document_file_already_exists_no_overwrite(override_get_current_user, mocker, session):
#     """
#     Test KYC document replacement when the file already exists, and overwrite is False.
#     """
#     async for session_instance in session:
#         mocker.patch('app.repositories.user_repository.db.session', session_instance)
#         await insert_mock_corporate_and_user(session_instance)

#         # Mock the existing document
#         existing_document = KycDocument(
#             id=1,
#             document_type="Identity Document", 
#             file_path="some/path/to/existing_document.pdf",
#             uploaded_by_user_id=12345
#         )
#         mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=existing_document)

#         test_file = UploadFile(filename="existing_test_kyc_document.pdf", file=io.BytesIO(b"Existing Dummy content"))

#         # Mock the GCP file upload to simulate the file already exists
#         mocker.patch('app.services.gcp_storage_service.GCPStorageService.save_file', side_effect=HTTPException(status_code=409, detail="File already exists"))

#         try:
#             # Perform the PUT request
#             async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
#                 response = await ac.put(
#                     f"/corporate-admin/kyc/1",  # Use valid document ID
#                     files={"file": ("existing_test_kyc_document.pdf", test_file.file, "application/pdf")}
#                 )

#             # Assert that it returns a 409 due to file conflict
#             assert response.status_code == 409
#             response_json = response.json()
#             assert response_json["status"] == "error"
#             assert "File already exists" in response_json["message"]
#         finally:
#             await session_instance.close()

# @pytest.mark.asyncio(loop_scope='session')
# async def test_kyc_replace_document_with_overwrite(override_get_current_user, mocker, session):
#     """
#     Test KYC document replacement when overwrite is True, replacing the old file.
#     """
#     async for session_instance in session:
#         mocker.patch('app.repositories.user_repository.db.session', session_instance)
#         await insert_mock_corporate_and_user(session_instance)

#         # Mock the existing document
#         existing_document = KycDocument(
#             id=1,
#             document_type="Identity Document", 
#             file_path="some/path/to/existing_document.pdf",
#             uploaded_by_user_id=12345
#         )
#         mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=existing_document)

#         test_file = UploadFile(filename="updated_test_kyc_document.pdf", file=io.BytesIO(b"Updated Dummy content"))

#         # Mock the GCP file upload to allow overwrite
#         mocker.patch('app.services.gcp_storage_service.GCPStorageService.save_file', return_value=f"https://storage.googleapis.com/bucket/{test_file.filename}")

#         try:
#             # Perform the PUT request
#             async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
#                 response = await ac.put(
#                     f"/corporate-admin/kyc/1",  # Use valid document ID
#                     files={"file": ("updated_test_kyc_document.pdf", test_file.file, "application/pdf")}
#                 )

#             # Assert that it returns 200 for successful replacement
#             assert response.status_code == 200
#             response_json = response.json()
#             assert response_json["status"] == "success"
#             assert "updated_test_kyc_document.pdf" in response_json["data"]["file_url"]
#         finally:
#             await session_instance.close()
