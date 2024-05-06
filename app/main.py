from fastapi import FastAPI
from .config import db


def init_app():

    server = FastAPI(
        title="'Amua's Backend'",
        description="Upload and analys you statements",
        version="1.0.0"
    )

    @server.on_event("startup")
    async def startup():
        await db.init()
        await db.create_all()

    @server.on_event("shutdown")
    async def shutdown():
        await db.close()

    return server


app = init_app()