from fastapi import APIRouter
from . import chat, documents, health

router = APIRouter()

router.include_router(chat.router, prefix="/chat", tags=["chat"])
router.include_router(documents.router, prefix="/documents", tags=["documents"])
router.include_router(health.router, prefix="/health", tags=["health"])
