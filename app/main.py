from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from decouple import config

from .config import db
from .routes import auth_routes, admin_routes, corp_admin_routes, user_routes, billing_routes, subscription_routes, webhook_routes, wallet_routes
from .utils.seeders.create_default_admin import create_default_admin
from .utils.seeders.role_seeder import seed_roles
from .utils.seeders.subscription_type_seeder import seed_subscription_types

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup code
    await db.init()
    await db.create_all()
    await seed_roles(db.session)
    await seed_subscription_types(db.session)
    # Create default admin user
    await create_default_admin()
    
    yield
    
    # Shutdown code
    await db.close()

def init_app():
    server = FastAPI(
        title="'Amua's Backend'",
        description="Amua Refined API: Effortlessly Upload and Analyze Financial Statements with Seamless Integration",
        version="1.0.0",
        lifespan=lifespan
    )

    origins = config('ALLOWED_ORIGINS', default='http://localhost:5173').split(',')

    server.add_middleware(
        CORSMiddleware,
        allow_origins=origins,
        allow_credentials=True,
        allow_methods=['*'],
        allow_headers=['*']
    )

    server.include_router(auth_routes.router)
    server.include_router(corp_admin_routes.router)
    server.include_router(admin_routes.router)
    server.include_router(user_routes.router)
    server.include_router(wallet_routes.router)
    server.include_router(subscription_routes.router)
    server.include_router(webhook_routes.router)
    server.include_router(billing_routes.router)

    return server

app = init_app()
