"""
Health check endpoints.
"""

from fastapi import APIRouter
from datetime import datetime
from loguru import logger
from core.container import container

router = APIRouter()


@router.get("/")
async def health_check():
    """Basic health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "0.1.0",
    }


@router.get("/detailed")
async def detailed_health_check():
    """Detailed health check including system status."""
    services = {}

    if not container.is_initialized:
        return {
            "status": "initializing",
            "timestamp": datetime.utcnow().isoformat(),
            "version": "0.1.0",
            "message": "Container not yet initialized",
        }

    # Check Ollama
    try:
        ollama_status = await container.ollama_service.check_connection()
        services["ollama"] = "healthy" if ollama_status else "unhealthy"
    except Exception as e:
        logger.error(f"Ollama health check failed: {e}")
        services["ollama"] = "error"

    # Check Vector Store
    try:
        vector_stats = container.vector_store.get_stats()
        services["vector_db"] = {
            "status": "healthy",
            "documents": vector_stats.get("total_documents", 0),
            "dimension": vector_stats.get("dimension", 0),
        }
    except Exception as e:
        logger.error(f"Vector DB health check failed: {e}")
        services["vector_db"] = "error"

    # Check RAG Pipeline
    try:
        rag_stats = container.rag_pipeline.get_knowledge_stats()
        services["rag_pipeline"] = {
            "status": "healthy",
            "documents": rag_stats.get("total_documents", 0),
        }
    except Exception as e:
        logger.error(f"RAG pipeline health check failed: {e}")
        services["rag_pipeline"] = "error"

    # Check Agent System (placeholder - would need to implement in DisasterAgent)
    services["agent_system"] = "not_implemented"

    # Redis check (placeholder - would implement actual Redis check)
    services["redis"] = "not_configured"

    # Overall status
    all_healthy = all(
        status == "healthy"
        or (isinstance(status, dict) and status.get("status") == "healthy")
        for status in services.values()
        if status != "not_configured"
    )

    return {
        "status": "healthy" if all_healthy else "degraded",
        "timestamp": datetime.utcnow().isoformat(),
        "version": "0.1.0",
        "services": services,
    }
