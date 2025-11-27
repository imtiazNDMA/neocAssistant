"""
RAG (Retrieval-Augmented Generation) pipeline for disaster management.
"""

from typing import List, Dict, Any, Optional
from loguru import logger


class RAGPipeline:
    """RAG pipeline for context-aware responses."""

    def __init__(self, vector_store=None, ollama_service=None, cache_service=None):
        # Import for backward compatibility
        if vector_store is None or ollama_service is None:
            from .vector_store import vector_store as default_vector_store
            from .ollama_service import ollama_service as default_ollama_service

            vector_store = vector_store or default_vector_store
            ollama_service = ollama_service or default_ollama_service

        self.vector_store = vector_store
        self.ollama_service = ollama_service
        self.cache_service = cache_service
        self.max_context_docs = 5
        self.similarity_threshold = 0.3

    async def process_query(
        self,
        query: str,
        session_context: Optional[Dict[str, Any]] = None,
        stream: bool = False,
    ) -> Dict[str, Any]:
        """Process a query through the RAG pipeline."""
        try:
            # Check cache for non-streaming responses
            if not stream and self.cache_service:
                cached_response = await self.cache_service.get_rag_response_cache(
                    query, context=str(session_context)
                )
                if cached_response:
                    logger.info("Returning cached RAG response")
                    return {
                        "response": cached_response,
                        "sources": [],
                        "context": session_context or {},
                        "cached": True,
                    }

            # Step 1: Retrieve relevant documents
            retrieved_docs = self._retrieve_documents(query)

            # Step 2: Build context from retrieved documents
            context = self._build_context(retrieved_docs, session_context)

            # Step 3: Generate response
            if stream:
                response_generator = self.ollama_service.generate_stream(
                    query, context=context
                )
                return {
                    "response": response_generator,
                    "sources": retrieved_docs,
                    "context": context,
                }
            else:
                response = await self.ollama_service.generate_response(
                    query, context=context
                )

                # Cache the response
                if self.cache_service:
                    await self.cache_service.set_rag_response_cache(
                        query, response, context=str(session_context)
                    )

                return {
                    "response": response,
                    "sources": retrieved_docs,
                    "context": context,
                }

        except Exception as e:
            logger.error(f"Error in RAG pipeline: {e}")
            raise

    def _retrieve_documents(self, query: str) -> List[Dict[str, Any]]:
        """Retrieve relevant documents for the query."""
        try:
            # Search vector store
            results = self.vector_store.search(query, k=self.max_context_docs)

            # Filter by similarity threshold
            filtered_results = [
                doc
                for doc in results
                if doc.get("similarity_score", 0) >= self.similarity_threshold
            ]

            logger.info(
                f"Retrieved {len(filtered_results)} relevant documents for query"
            )
            return filtered_results

        except Exception as e:
            logger.error(f"Error retrieving documents: {e}")
            return []

    def _build_context(
        self,
        retrieved_docs: List[Dict[str, Any]],
        session_context: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Build context string from retrieved documents and session context."""
        context_parts = []

        # Add retrieved documents context
        if retrieved_docs:
            context_parts.append("Relevant Information from Knowledge Base:")
            for i, doc in enumerate(retrieved_docs, 1):
                doc_text = doc["text"]
                metadata = doc.get("metadata", {})
                category = metadata.get("category", "general")
                priority = metadata.get("priority", "medium")

                context_parts.append(
                    f"{i}. [{category.upper()} - Priority: {priority}] {doc_text}"
                )

        # Add session context if available
        if session_context:
            context_parts.append("\\nCurrent Session Context:")
            if "disaster_type" in session_context:
                context_parts.append(
                    f"- Active Disaster: {session_context['disaster_type']}"
                )
            if "location" in session_context:
                context_parts.append(f"- Location: {session_context['location']}")
            if "severity" in session_context:
                context_parts.append(f"- Severity Level: {session_context['severity']}")
            if "recent_actions" in session_context:
                context_parts.append(
                    f"- Recent Actions: {session_context['recent_actions']}"
                )

        return (
            "\\n\\n".join(context_parts)
            if context_parts
            else "No specific context available."
        )

    async def add_knowledge(
        self, texts: List[str], metadata: List[Dict[str, Any]] = None
    ) -> List[str]:
        """Add new knowledge to the RAG system."""
        try:
            doc_ids = self.vector_store.add_documents(texts, metadata)
            self.vector_store.save()
            logger.info(f"Added {len(texts)} new documents to knowledge base")
            return doc_ids
        except Exception as e:
            logger.error(f"Error adding knowledge: {e}")
            raise

    def get_knowledge_stats(self) -> Dict[str, Any]:
        """Get statistics about the knowledge base."""
        return self.vector_store.get_stats()

    async def search_knowledge(self, query: str, k: int = 10) -> List[Dict[str, Any]]:
        """Search the knowledge base without generating a response."""
        return self.vector_store.search(query, k=k)

    def update_config(
        self,
        max_context_docs: Optional[int] = None,
        similarity_threshold: Optional[float] = None,
    ):
        """Update RAG pipeline configuration."""
        if max_context_docs is not None:
            self.max_context_docs = max_context_docs
        if similarity_threshold is not None:
            self.similarity_threshold = similarity_threshold

        logger.info(
            f"Updated RAG config: max_docs={self.max_context_docs}, threshold={self.similarity_threshold}"
        )


# Global instance
rag_pipeline = RAGPipeline()
