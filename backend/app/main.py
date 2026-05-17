from fastapi import FastAPI

from app.api.routes import router
from app.config import settings


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="Private backend for syncing transactions and serving gamified budget data.",
)
app.include_router(router, prefix="/api")
