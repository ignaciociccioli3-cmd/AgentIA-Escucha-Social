from fastapi import APIRouter

from app.api.routes import admin, dashboard, ingestion

api_router = APIRouter()
api_router.include_router(dashboard.router)
api_router.include_router(admin.router)
api_router.include_router(ingestion.router)
