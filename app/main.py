from fastapi import FastAPI
from contextlib import asynccontextmanager
from .config import db
from .routes import auth_routes

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup code
    await db.init()
    await db.create_all()
    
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
