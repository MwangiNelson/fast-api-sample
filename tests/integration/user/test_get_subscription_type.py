import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from tests.integration.test_utils import seed_subscription_types


@pytest.mark.asyncio(loop_scope="session")
async def test_get_subscription_type_success(session, mocker):

    async for session_instance in session:
        await seed_subscription_types(session_instance)
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/user/subscription-types")
            assert response.status_code == 200
            response_json = response.json()
            assert response_json['status'] == 'success'
            assert response_json['message'] == 'All subscription types fetched successfully'
            assert response_json['data'] != None
    

@pytest.mark.asyncio(loop_scope="session")
async def test_get_subscription_type_no_data(session, mocker):

    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/user/subscription-types")
            assert response.status_code == 200
            response_json = response.json()
            assert response_json['status'] == 'success'
            assert response_json['message'] == 'No subscription types found'
            assert response_json['data'] == None


@pytest.mark.asyncio(loop_scope="session")
async def test_get_subscription_type_corporate(session, mocker):
    """
    Test to get all subscription types for corporate users
    """

    async for session_instance in session:
        await seed_subscription_types(session_instance)
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/user/subscription-types?is_corporate=true")
            assert response.status_code == 200
            response_json = response.json()
            assert response_json['status'] == 'success'
            assert response_json['message'] == 'All subscription types fetched successfully'
            assert response_json['data'] != None


@pytest.mark.asyncio(loop_scope="session")
async def test_get_subscription_type_individual(session, mocker):
    """
    Test to get all subscription types for individual users
    """

    async for session_instance in session:
        await seed_subscription_types(session_instance)
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/user/subscription-types?is_corporate=false")
            assert response.status_code == 200
            response_json = response.json()
            assert response_json['status'] == 'success'
            assert response_json['message'] == 'All subscription types fetched successfully'
            assert response_json['data'] != None


@pytest.mark.asyncio(loop_scope="session")
async def test_get_subscription_type_error(session, mocker):

    async for session_instance in session:
        mocker.patch('app.repositories.user_repository.db.session', session_instance)
        mocker.patch('app.controllers.user.subscription_controller.get_all_subscription_types', side_effect=Exception('An error occurred'))
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
            response = await ac.get("/user/subscription-types")
            assert response.status_code == 500
            response_json = response.json()
            assert response_json['status'] == 'error'
            assert response_json['message'] == 'An error occurred while fetching subscription types'
            assert response_json['data'] == None