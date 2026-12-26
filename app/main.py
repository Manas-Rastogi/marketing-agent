from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.chat import router as chat_router
from app.database.session import create_tables


@asynccontextmanager
async def lifespan(app):
    create_tables()
    yield


app = FastAPI(
    title="Marketing AI Agent",
    description="AI Agent for Google Ads and GA4 analysis",
    lifespan=lifespan
)

app.include_router(chat_router)