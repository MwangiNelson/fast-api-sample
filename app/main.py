from fastapi import FastAPI
from contextlib import asynccontextmanager
from .config import db
from .routes import auth_routes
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

    server.include_router(auth_routes.router)

    return server

app = init_app()
