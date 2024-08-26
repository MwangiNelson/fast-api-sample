from fastapi import FastAPI
from .config import db
from .routes import auth_routes


def init_app():

    server = FastAPI(
        title="'Amua's Backend'",
        description="Amua Refined API: Effortlessly Upload and Analyze Financial Statements with Seamless Integration",
        version="1.0.0"
    )

    @server.on_event("startup")
    async def startup():
        await db.init()
        await db.create_all()

    @server.on_event("shutdown")
    async def shutdown():
        await db.close()
    
    server.include_router(auth_routes.router)

    return server


app = init_app()