import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from tests.integration.test_utils import create_admin_locally, seed_roles_locally, seed_subscription, seed_billing, seed_corporate_and_user


@pytest.mark.asyncio(loop_scope="session")
async def test_get_active_subscriptions_success(mock_jwt_bearer_with_corporate_admin, session, mocker):
    
        async for session_instance in session:
            await seed_roles_locally(session_instance)
            await create_admin_locally(session_instance)
            await seed_corporate_and_user(session_instance)
            await seed_billing(session_instance)
            await seed_subscription(session_instance, user_id=12345, billing_id=1)
            mocker.patch('app.repositories.user_repository.db.session', session_instance)
            async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
                response = await ac.get("/user/subscriptions")
                assert response.status_code == 200
                response_json = response.json()
                assert response_json['status'] == 'success'
                assert response_json['message'] == 'All active subscriptions fetched successfully'
                assert response_json['data'] != None


@pytest.mark.asyncio(loop_scope="session")
async def test_get_active_subscriptions_no_data(mock_jwt_bearer_with_corporate_admin, session, mocker):

    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/user/subscriptions")
            assert response.status_code == 200
            response_json = response.json()
            assert response_json['status'] == 'success'
            assert response_json['message'] == 'No active subscriptions found for this user'
            assert response_json['data'] == None


@pytest.mark.asyncio(loop_scope="session")
async def test_get_active_subscriptions_error(mock_jwt_bearer_with_corporate_admin, session, mocker):

    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.controllers.user.subscription_controller.SubscriptionRepo.get_active_subscription', side_effect=Exception('An error occurred'))
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/user/subscriptions")
            assert response.status_code == 500
            response_json = response.json()
            assert response_json['status'] == 'error'
            assert response_json['data'] == None


@pytest.mark.asyncio(loop_scope="session")
async def test_get_active_subscriptions_auth_error(session, mocker):

    async for session_instance in session:
        await seed_roles_locally(session_instance)
        await create_admin_locally(session_instance)
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/user/subscriptions")
            assert response.status_code == 403
            response_json = response.json()
            assert response_json['detail'] == 'Not authenticated'
