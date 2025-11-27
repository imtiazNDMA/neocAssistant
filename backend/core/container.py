"""
Dependency injection container for managing service instances and their lifecycles.
"""

from typing import Optional
from contextlib import asynccontextmanager
from loguru import logger

from services.vector_store import VectorStore
from services.ollama_service import OllamaService
from services.rag_pipeline import RAGPipeline
from services.document_ingestion import DocumentIngestionService
from services.cache_service import CacheService


class Container:
    """Dependency injection container for managing service instances."""

    def __init__(self):
        self._vector_store: Optional[VectorStore] = None
        self._ollama_service: Optional[OllamaService] = None
        self._rag_pipeline: Optional[RAGPipeline] = None
        self._document_ingestion: Optional[DocumentIngestionService] = None
        self._cache_service: Optional[CacheService] = None
        self._initialized = False

    async def initialize(self):
        """Initialize all services asynchronously."""
        if self._initialized:
            return

        try:
            logger.info("Initializing dependency injection container...")

            # Initialize services in dependency order
            self._ollama_service = OllamaService()

            # Note: Ollama connection check moved to lazy initialization
            # to avoid hanging during startup

            self._cache_service = CacheService()
            await self._cache_service.initialize()

            # Initialize vector store with LangChain embeddings from Ollama service
            embeddings_model = self._ollama_service.get_embeddings_model()
            self._vector_store = VectorStore(
                cache_service=self._cache_service, embeddings_model=embeddings_model
            )
            self._document_ingestion = DocumentIngestionService()
            self._rag_pipeline = RAGPipeline(
                vector_store=self._vector_store,
                ollama_service=self._ollama_service,
                cache_service=self._cache_service,
            )

            self._initialized = True
            logger.info("Dependency injection container initialized successfully")

        except Exception as e:
            logger.error(f"Failed to initialize container: {e}")
            await self.cleanup()
            raise

    async def cleanup(self):
        """Cleanup all services."""
        logger.info("Cleaning up dependency injection container...")

        try:
            if self._cache_service:
                await self._cache_service.close()
        except Exception as e:
            logger.error(f"Error closing cache service: {e}")

        try:
            if self._ollama_service:
                await self._ollama_service.close()
        except Exception as e:
            logger.error(f"Error closing Ollama service: {e}")

        try:
            if self._vector_store:
                self._vector_store.close()
        except Exception as e:
            logger.error(f"Error closing vector store: {e}")

        # Reset state
        self._vector_store = None
        self._ollama_service = None
        self._rag_pipeline = None
        self._document_ingestion = None
        self._cache_service = None
        self._initialized = False

        logger.info("Dependency injection container cleanup complete")

    @property
    def vector_store(self) -> VectorStore:
        """Get vector store instance."""
        if not self._initialized or self._vector_store is None:
            raise RuntimeError(
                "Container not initialized or vector store not available"
            )
        return self._vector_store

    @property
    def ollama_service(self) -> OllamaService:
        """Get Ollama service instance."""
        if not self._initialized or self._ollama_service is None:
            raise RuntimeError(
                "Container not initialized or Ollama service not available"
            )
        return self._ollama_service

    @property
    def rag_pipeline(self) -> RAGPipeline:
        """Get RAG pipeline instance."""
        if not self._initialized or self._rag_pipeline is None:
            raise RuntimeError(
                "Container not initialized or RAG pipeline not available"
            )
        return self._rag_pipeline

    @property
    def document_ingestion(self) -> DocumentIngestionService:
        """Get document ingestion service instance."""
        if not self._initialized or self._document_ingestion is None:
            raise RuntimeError(
                "Container not initialized or document ingestion not available"
            )
        return self._document_ingestion

    @property
    def cache_service(self) -> CacheService:
        """Get cache service instance."""
        if not self._initialized or self._cache_service is None:
            raise RuntimeError(
                "Container not initialized or cache service not available"
            )
        return self._cache_service

    @property
    def is_initialized(self) -> bool:
        """Check if container is initialized."""
        return self._initialized


# Global container instance
container = Container()


@asynccontextmanager
async def lifespan_container(app):
    """FastAPI lifespan context manager for container management."""
    await container.initialize()
    yield
    await container.cleanup()
