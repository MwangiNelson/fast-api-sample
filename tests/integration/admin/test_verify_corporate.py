import pytest
from unittest.mock import patch

from sqlalchemy import text
from httpx import ASGITransport, AsyncClient

from app.models.kyc_document import KycDocument, DocumentStatus, DocumentType
from app.models.corporate import VerificationStatus, Corporate
from app.helpers.logging_config import get_logger
from app.main import app
from app.repositories.kyc_repository import KycRepo
from app.repositories.corporate_repository import CorporateRepo
from app.utils.seeders.role_seeder import seed_roles


logger = get_logger(__name__)

@pytest.mark.asyncio(loop_scope='session')
async def test_update_kyc_document_status_success(mock_jwt_bearer, create_corporate, create_user, mocker, session):
    """
    Test successful KYC document status update and verify corporate verification status 
    only after all documents are approved.
    """
    async for session_instance in session:
        # Patch session to use a mock and seed roles
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Sets up a corporate record
        corporate_id = await create_corporate(session_instance)

        # Creates a corporate admin user
        await create_user(session_instance, role_name="CorporateAdmin", corporate=True, corporate_id=corporate_id)

        # Prepares some test KYC documents (all initially pending)
        kyc_documents = [
            KycDocument(corporate_id=corporate_id, document_type=DocumentType.COMPANY_PIN, 
                        file_path='dummy+path1', status=DocumentStatus.PENDING, uploaded_by_user_id=1),
            KycDocument(corporate_id=corporate_id, document_type=DocumentType.COMPANY_ADDRESS, 
                        file_path='dummy+path2', status=DocumentStatus.PENDING, uploaded_by_user_id=1),
            KycDocument(corporate_id=corporate_id, document_type=DocumentType.CERTIFICATE_OF_INCORPORATION, 
                        file_path='dummy+path3', status=DocumentStatus.PENDING, uploaded_by_user_id=1)
        ]

        # Inserts the intialised KYC objs into the database
        created_kyc_documents = []
        for kyc_document in kyc_documents:
            created_document = await KycRepo.create(kyc_document)
            created_kyc_documents.append(created_document)

        # Patch CorporateRepo to return a mocked corporate object
        corporate = Corporate(id=corporate_id, corporate_name="Test Corporate", 
                              corporate_address="123 Corporate Lane", verification_status=VerificationStatus.PENDING, industry="Tech")
        mocker.patch('app.repositories.corporate_repository.CorporateRepo.get_by_id', return_value=corporate)

        # Loop through and approve KYC documents one by one
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            for i, kyc_document in enumerate(created_kyc_documents):
                response = await ac.patch(f"/admin/kyc_documents/{kyc_document.id}/update_status", 
                                          params={"new_status": DocumentStatus.APPROVED.value})
                response_json = response.json()

                # Check if the response status is 200 and successful
                assert response.status_code == 200, f"Expected 200 OK, got {response.status_code}"
                assert response_json['status'] == 'success'
                assert response_json['message'] == 'KYC document status updated successfully.'

                # Fetch corporate status after each document is updated
                updated_corporate = await session_instance.execute(
                    text("SELECT * FROM corporates WHERE id = :corporate_id"), {"corporate_id": corporate_id}
                )
                updated_corporate = updated_corporate.fetchone()

                # Ensure we got a valid corporate entry
                assert updated_corporate is not None, f"Corporate with ID {corporate_id} should exist."

                # Check the current verification status after each KYC update
                verification_status_str = updated_corporate[3]
                verification_status = VerificationStatus(verification_status_str.lower())

                # Logging current status for clarity
                logger.info(f"Updated corporate verification status after document {i + 1}: {verification_status}")

                if i < len(created_kyc_documents) - 1:
                    # For the first two documents, corporate should still be pending
                    assert verification_status == VerificationStatus.PENDING, (
                        f"Expected PENDING, got {verification_status} after updating {i + 1} documents."
                    )
                else:
                    # After the last document, the corporate should be approved
                    assert verification_status == VerificationStatus.APPROVED, (
                        f"Expected APPROVED, got {verification_status} after all documents were approved."
                    )

@pytest.mark.asyncio(loop_scope='session')
async def test_update_kyc_document_status_unauthorized(create_corporate, create_user, mocker, session):
    """
    Test unauthorized user trying to update KYC document status.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Create a corporate entity
        corporate_id = await create_corporate(session_instance)

        # Create a regular user (not an admin)
        await create_user(session_instance, role_name="RegularUser")

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(
                f"/admin/kyc_documents/1/update_status",
                params={"new_status": DocumentStatus.REJECTED.value}
            )

        # Verify that the request is forbidden
        assert response.status_code == 403, f"Expected 403 Forbidden, got {response.status_code}"

@pytest.mark.asyncio(loop_scope='session')
async def test_update_kyc_document_status_invalid_status(mock_jwt_bearer, create_corporate, create_user, mocker, session):
    """
    Test updating a KYC document with an invalid status.

    This test ensures that when an invalid status is provided in the request 
    (e.g., a status not defined in the `DocumentStatus` enum), the system 
    returns a 422 Unprocessable Entity status code.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)
        # Create a corporate entity
        corporate_id = await create_corporate(session_instance)

        # Create a corporate admin user
        await create_user(session_instance, role_name="CorporateAdmin", corporate=True, corporate_id=corporate_id)
        doc = KycDocument(corporate_id=corporate_id, document_type=DocumentType.COMPANY_PIN, 
                        file_path='dummy+path1', status=DocumentStatus.PENDING, uploaded_by_user_id=1)
        # Create a mock KYC document for the corporate
        kyc_document = await KycRepo.create(doc)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(
                f"/admin/kyc_documents/{kyc_document.id}/update_status",
                params={"new_status": "INVALID_STATUS"}  # Invalid status to trigger error
            )

        # Verify that the response returns a validation error
        assert response.status_code == 422, f"Expected 422 Unprocessable Entity, got {response.status_code}"

@pytest.mark.asyncio(loop_scope='session')
async def test_update_non_existent_kyc_document(mock_jwt_bearer, create_corporate, create_user, mocker, session):
    """
    Test updating a non-existent KYC document.
    """
    async for session_instance in session:
        # Patch session to use a mock and seed roles
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)
        # Create a corporate entity
        corporate_id = await create_corporate(session_instance)

        # Create a corporate admin user
        await create_user(session_instance, role_name="CorporateAdmin", corporate=True, corporate_id=corporate_id)

        # Mock KycRepo.get_by_id to return None, simulating a non-existent document
        mocker.patch('app.repositories.kyc_repository.KycRepo.get_by_id', return_value=None)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(
                "/admin/kyc_documents/999/update_status",
                params={"new_status": DocumentStatus.REJECTED.value}  # Attempt to update a non-existent document
            )

        # Verify that the response returns a 404 error
        assert response.status_code == 404, f"Expected 404 Not Found, got {response.status_code}"

@pytest.mark.asyncio(loop_scope='session')
async def test_update_kyc_document_corporate_not_found(mock_jwt_bearer, create_corporate, create_user, mocker, session):
    """
    Test KYC document update when the corporate entity is not found.
    """
    async for session_instance in session:
        # Patch session to use a mock and seed roles
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)
        # Create a corporate entity
        corporate_id = await create_corporate(session_instance)

        # Create a corporate admin user
        await create_user(session_instance, role_name="CorporateAdmin", corporate=True, corporate_id=corporate_id)

        doc = KycDocument(corporate_id=corporate_id, document_type=DocumentType.COMPANY_PIN, 
                        file_path='dummy+path1', status=DocumentStatus.PENDING, uploaded_by_user_id=1)
        # Create a mock KYC document for the corporate
        kyc_document = await KycRepo.create(doc)

        # Mock CorporateRepo.get_by_id to return None, simulating the corporate not found
        mocker.patch('app.repositories.corporate_repository.CorporateRepo.get_by_id', return_value=None)

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(
                f"/admin/kyc_documents/{kyc_document.id}/update_status",
                params={"new_status": DocumentStatus.APPROVED.value}
            )

        # Verify that the response returns a 404 error for corporate not found
        assert response.status_code == 404, f"Expected 404 Not Found, got {response.status_code}"

@pytest.mark.asyncio(loop_scope='session')
async def test_partial_document_approval(mock_jwt_bearer, create_corporate, create_user, mocker, session):
    """
    Test that the corporate status remains PENDING until all KYC documents are approved.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        corporate_id = await create_corporate(session_instance)

        # Create an admin user
        await create_user(session_instance, role_name="CorporateAdmin", corporate=True, corporate_id=corporate_id)

        # Prepare KYC documents with mixed statuses
        kyc_documents = [
            KycDocument(corporate_id=corporate_id, document_type=DocumentType.COMPANY_PIN, 
                        file_path='dummy+path1', status=DocumentStatus.APPROVED, uploaded_by_user_id=1),
            KycDocument(corporate_id=corporate_id, document_type=DocumentType.COMPANY_ADDRESS, 
                        file_path='dummy+path2', status=DocumentStatus.PENDING, uploaded_by_user_id=1),
            KycDocument(corporate_id=corporate_id, document_type=DocumentType.CERTIFICATE_OF_INCORPORATION, 
                        file_path='dummy+path3', status=DocumentStatus.PENDING, uploaded_by_user_id=1)
        ]
        for doc in kyc_documents:
            await KycRepo.create(doc)

        # Mock CorporateRepo.get_by_id to return a corporate instance
        corporate = Corporate(id=corporate_id, corporate_name="Test Corporate", 
                              corporate_address="123 Corporate Lane", verification_status=VerificationStatus.PENDING, industry="Tech")
        mocker.patch('app.repositories.corporate_repository.CorporateRepo.get_by_id', return_value=corporate)

        # Patch one document to APPROVED and check corporate status remains PENDING
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(f"/admin/kyc_documents/{kyc_documents[1].id}/update_status", 
                                      params={"new_status": DocumentStatus.APPROVED.value})
            assert response.status_code == 200, f"Expected 200 OK, got {response.status_code}"

            # Check if the corporate status is still PENDING (because not all documents are approved)
            updated_corporate = await session_instance.execute(
                text("SELECT * FROM corporates WHERE id = :corporate_id"), {"corporate_id": corporate_id}
            )
            updated_corporate = updated_corporate.fetchone()
            verification_status_str = updated_corporate[3]
            assert verification_status_str.lower() == VerificationStatus.PENDING.value, (
        f"Expected PENDING, got {verification_status_str}"
    )
            
@pytest.mark.asyncio(loop_scope='session')
async def test_document_already_in_desired_status(mock_jwt_bearer, create_corporate, create_user, mocker, session):
    """
    Test that updating a document that's already in the desired status does not cause unnecessary changes.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Create a corporate entity and KYC document
        corporate_id = await create_corporate(session_instance)
        await create_user(session_instance, role_name="CorporateAdmin", corporate=True, corporate_id=corporate_id)

        doc = KycDocument(corporate_id=corporate_id, document_type=DocumentType.COMPANY_PIN, 
                          file_path='dummy+path1', status=DocumentStatus.APPROVED, uploaded_by_user_id=1)
        kyc_document = await KycRepo.create(doc)

        # Try updating to the same status (APPROVED)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(
                f"/admin/kyc_documents/{kyc_document.id}/update_status",
                params={"new_status": DocumentStatus.APPROVED.value}
            )

        # Verify that no actual change was necessary
        assert response.status_code == 200, f"Expected 200 OK, got {response.status_code}"
        assert response.json()['message'] == 'KYC document status updated successfully.'

@pytest.mark.asyncio(loop_scope='session')
async def test_rejected_documents_lead_to_corporate_rejection(mock_jwt_bearer, create_corporate, create_user, mocker, session):
    """
    Test that a rejected KYC document leads to the corporate's verification status being set to REJECTED.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Create a corporate entity and KYC document
        corporate_id = await create_corporate(session_instance)
        # Update the corporate status to 'pending' for this test case
        await session_instance.execute(
            text("UPDATE corporates SET verification_status = 'pending' WHERE id = :corporate_id"),
            {"corporate_id": corporate_id}
        )
        await create_user(session_instance, role_name="CorporateAdmin", corporate=True, corporate_id=corporate_id)

        doc = KycDocument(corporate_id=corporate_id, document_type=DocumentType.COMPANY_PIN, 
                          file_path='dummy+path1', status=DocumentStatus.PENDING, uploaded_by_user_id=1)
        kyc_document = await KycRepo.create(doc)

        # Reject the KYC document
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(
                f"/admin/kyc_documents/{kyc_document.id}/update_status",
                params={"new_status": DocumentStatus.REJECTED.value}
            )

        # Verify that the corporate status is now REJECTED
        updated_corporate = await session_instance.execute(
            text("SELECT * FROM corporates WHERE id = :corporate_id"), {"corporate_id": corporate_id}
        )
        updated_corporate = updated_corporate.fetchone()
        verification_status_str = updated_corporate[3]
        logger.info(f"Updated corporate after rejecting a document: {updated_corporate}")

        assert verification_status_str.lower() == VerificationStatus.REJECTED.value, f"Expected REJECTED, got {verification_status_str.lower()}"

@pytest.mark.asyncio(loop_scope='session')
async def test_update_after_corporate_approved(mock_jwt_bearer, create_corporate, create_user, mocker, session):
    """
    Test that no updates to individual KYC documents affect the corporate after the corporate is approved.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Create a corporate entity and approve all KYC documents
        corporate_id = await create_corporate(session_instance)
        await create_user(session_instance, role_name="CorporateAdmin", corporate=True, corporate_id=corporate_id)

        # Pre-approve the corporate by approving all KYC docs
        doc1 = KycDocument(corporate_id=corporate_id, document_type=DocumentType.COMPANY_PIN, 
                           file_path='dummy+path1', status=DocumentStatus.APPROVED, uploaded_by_user_id=1)
        doc2 = KycDocument(corporate_id=corporate_id, document_type=DocumentType.COMPANY_ADDRESS, 
                           file_path='dummy+path2', status=DocumentStatus.APPROVED, uploaded_by_user_id=1)
        doc3 = KycDocument(corporate_id=corporate_id, document_type=DocumentType.CERTIFICATE_OF_INCORPORATION, 
                           file_path='dummy+path3', status=DocumentStatus.APPROVED, uploaded_by_user_id=1)
        
        kyc_documents = [doc1, doc2, doc3]
        for doc in kyc_documents:
            await KycRepo.create(doc)

        # Corporate should now be approved
        corporate = await CorporateRepo.get_by_id(corporate_id)
        assert corporate.verification_status == VerificationStatus.APPROVED

        # Try to reject one of the documents after approval
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(
                f"/admin/kyc_documents/{kyc_documents[0].id}/update_status",
                params={"new_status": DocumentStatus.REJECTED.value}
            )

        # Verify that the corporate status remains APPROVED
        updated_corporate = await session_instance.execute(
            text("SELECT * FROM corporates WHERE id = :corporate_id"), {"corporate_id": corporate_id}
        )
        updated_corporate = updated_corporate.fetchone()
        logger.info(f"Updated corporate after rejecting a document: {updated_corporate}")
        verification_status_str = updated_corporate[3]
        assert verification_status_str.lower() == VerificationStatus.APPROVED.value, f"Expected APPROVED, got {verification_status_str}"

@pytest.mark.asyncio(loop_scope='session')
async def test_multiple_updates_same_document(mock_jwt_bearer, create_corporate, create_user, mocker, session):
    """
    Test that multiple updates to the same KYC document behave as expected.
    """
    async for session_instance in session:
        mocker.patch('app.utils.seeders.role_seeder.db.session', session_instance)
        await seed_roles(session_instance)

        # Create a corporate entity and KYC document
        corporate_id = await create_corporate(session_instance)
        await create_user(session_instance, role_name="CorporateAdmin", corporate=True, corporate_id=corporate_id)

        doc = KycDocument(corporate_id=corporate_id, document_type=DocumentType.COMPANY_PIN, 
                          file_path='dummy+path1', status=DocumentStatus.PENDING, uploaded_by_user_id=1)
        kyc_document = await KycRepo.create(doc)

        # Update the same document to APPROVED
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(
                f"/admin/kyc_documents/{kyc_document.id}/update_status",
                params={"new_status": DocumentStatus.APPROVED.value}
            )
            assert response.status_code == 200

        # Attempt to update it again to REJECTED
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.patch(
                f"/admin/kyc_documents/{kyc_document.id}/update_status",
                params={"new_status": DocumentStatus.REJECTED.value}
            )
            assert response.status_code == 200

        # Check if the last update is reflected
        updated_document = await KycRepo.get_by_id(kyc_document.id)
        assert updated_document.status == DocumentStatus.REJECTED, (
            f"Expected status REJECTED, got {updated_document.status}"
        )
