"""
API endpoints for neocGPT disaster management system.
"""

from fastapi import APIRouter
from .endpoints.chat import router as chat_router
from .endpoints.documents import router as documents_router
from .endpoints.health import router as health_router

router = APIRouter()

# Include sub-routers
router.include_router(chat_router, prefix="/chat", tags=["chat"])
router.include_router(documents_router, prefix="/documents", tags=["documents"])
router.include_router(health_router, prefix="/health", tags=["health"])
