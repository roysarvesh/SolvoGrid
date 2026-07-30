from fastapi import APIRouter

from app.api.routes import admin, chat, documents, feedback, health

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(chat.router)
api_router.include_router(feedback.router)
api_router.include_router(admin.router)
api_router.include_router(documents.router)
