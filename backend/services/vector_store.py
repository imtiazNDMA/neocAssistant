"""
Vector database service using FAISS for efficient similarity search.
"""

import faiss
import numpy as np
import pickle
import os
import asyncio
from typing import List, Optional, Dict, Any
from loguru import logger
from core.config import settings


class VectorStore:
    """FAISS-based vector store for document embeddings."""

    def __init__(self, cache_service=None, embeddings_model=None):
        self.embedding_model = embeddings_model  # LangChain embeddings model
        self._sentence_transformer = None  # Fallback for sentence-transformers
        self.index = None
        self.documents = []  # Store document metadata
        self.embeddings = []  # Store raw embeddings
        self.dimension = None
        self.db_path = settings.VECTOR_DB_PATH
        self.doc_id_to_index = {}  # O(1) lookup dictionary
        self._executor = None  # Lazy load
        self.cache_service = cache_service

        # Create directory if it doesn't exist
        os.makedirs(self.db_path, exist_ok=True)

        # Initialize index
        self._initialize_index()

    async def _generate_embeddings_async(self, texts: List[str]) -> np.ndarray:
        """Generate embeddings asynchronously using LangChain with caching."""
        # Check cache for single text
        if len(texts) == 1 and self.cache_service:
            cached_embedding = await self.cache_service.get_embedding_cache(texts[0])
            if cached_embedding:
                logger.debug("Using cached embedding")
                return np.array([cached_embedding])

        # Use LangChain embeddings if available, otherwise fallback to sentence-transformers
        if self.embedding_model and hasattr(self.embedding_model, "aembed_documents"):
            # LangChain embeddings
            try:
                if len(texts) == 1:
                    embeddings_list = await self.embedding_model.aembed_query(texts[0])
                    embeddings = np.array([embeddings_list])
                else:
                    embeddings_list = await self.embedding_model.aembed_documents(texts)
                    embeddings = np.array(embeddings_list)
            except Exception as e:
                logger.warning(
                    f"LangChain embeddings failed, falling back to sentence-transformers: {e}"
                )
                embeddings = await self._generate_embeddings_fallback(texts)
        else:
            # Fallback to sentence-transformers
            embeddings = await self._generate_embeddings_fallback(texts)

        # Cache single text embedding
        if len(texts) == 1 and self.cache_service:
            await self.cache_service.set_embedding_cache(
                texts[0], embeddings[0].tolist()
            )

        return embeddings

    async def _generate_embeddings_fallback(self, texts: List[str]) -> np.ndarray:
        """Fallback embedding generation using sentence-transformers."""
        if self._sentence_transformer is None:
            from sentence_transformers import SentenceTransformer

            self._sentence_transformer = SentenceTransformer(settings.EMBEDDING_MODEL)

        loop = asyncio.get_event_loop()
        embeddings = await loop.run_in_executor(
            self.executor,
            self._sentence_transformer.encode,
            texts,
            True,  # convert_to_numpy
        )
        return embeddings

    def _initialize_index(self):
        """Initialize FAISS index or load existing one."""
        index_file = os.path.join(self.db_path, "faiss.index")
        docs_file = os.path.join(self.db_path, "documents.pkl")

        if os.path.exists(index_file) and os.path.exists(docs_file):
            try:
                self.index = faiss.read_index(index_file)
                with open(docs_file, "rb") as f:
                    self.documents = pickle.load(f)

                # Load embeddings if available
                embeddings_file = os.path.join(self.db_path, "embeddings.pkl")
                if os.path.exists(embeddings_file):
                    with open(embeddings_file, "rb") as f:
                        self.embeddings = pickle.load(f)

                # Load document ID to index mapping if available, otherwise build it
                index_map_file = os.path.join(self.db_path, "doc_id_to_index.pkl")
                if os.path.exists(index_map_file):
                    with open(index_map_file, "rb") as f:
                        self.doc_id_to_index = pickle.load(f)
                else:
                    # Build O(1) lookup dictionary for backward compatibility
                    self.doc_id_to_index = {
                        doc["id"]: i for i, doc in enumerate(self.documents)
                    }

                self.dimension = self.index.d

                logger.info(
                    f"Loaded existing vector store with {len(self.documents)} documents"
                )
            except Exception as e:
                logger.error(f"Error loading vector store: {e}")
                self._create_new_index()
        else:
            self._create_new_index()

    def _create_new_index(self):
        """Create a new FAISS index."""
        # Hardcode dimension for all-MiniLM-L6-v2 (384)
        # TODO: Make this configurable based on model
        self.dimension = 384
        self.index = faiss.IndexFlatL2(self.dimension)
        self.documents = []
        self.embeddings = []
        self.doc_id_to_index = {}
        logger.info(f"Created new vector store with dimension {self.dimension}")

    async def add_documents_async(
        self, texts: List[str], metadata: List[Dict[str, Any]] = None
    ) -> List[str]:
        """Add documents to the vector store asynchronously."""
        if not texts:
            return []

        # Generate embeddings asynchronously
        logger.info(f"Generating embeddings for {len(texts)} documents")
        new_embeddings = await self._generate_embeddings_async(texts)

        # Add to FAISS index
        self.index.add(new_embeddings.astype("float32"))

        # Store documents and embeddings
        doc_ids = []
        for i, text in enumerate(texts):
            doc_id = f"doc_{len(self.documents) + i}"
            doc_metadata = metadata[i] if metadata and i < len(metadata) else {}

            doc_index = len(self.documents)
            self.documents.append(
                {"id": doc_id, "text": text, "metadata": doc_metadata}
            )
            self.embeddings.append(new_embeddings[i])
            self.doc_id_to_index[doc_id] = doc_index
            doc_ids.append(doc_id)

        logger.info(f"Added {len(texts)} documents to vector store")
        return doc_ids

    def add_documents(
        self, texts: List[str], metadata: List[Dict[str, Any]] = None
    ) -> List[str]:
        """Add documents to the vector store (synchronous wrapper)."""
        # Run async version in new event loop for backward compatibility
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                # If loop is already running, use run_until_complete in a thread
                import concurrent.futures

                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(
                        asyncio.run, self.add_documents_async(texts, metadata)
                    )
                    return future.result()
            else:
                return loop.run_until_complete(
                    self.add_documents_async(texts, metadata)
                )
        except RuntimeError:
            # No event loop, create new one
            return asyncio.run(self.add_documents_async(texts, metadata))

    async def search_async(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """Search for similar documents asynchronously."""
        if self.index.ntotal == 0:
            return []

        # Generate query embedding asynchronously
        query_embedding = await self._generate_embeddings_async([query])

        # Search
        distances, indices = self.index.search(query_embedding.astype("float32"), k)

        # Prepare results
        results = []
        for i, (dist, idx) in enumerate(zip(distances[0], indices[0])):
            if idx < len(self.documents) and idx >= 0:
                doc = self.documents[idx].copy()
                doc["similarity_score"] = float(
                    1 / (1 + dist)
                )  # Convert distance to similarity
                doc["distance"] = float(dist)
                results.append(doc)

        return results

    def search(self, query: str, k: int = 5) -> List[Dict[str, Any]]:
        """Search for similar documents (synchronous wrapper)."""
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import concurrent.futures

                with concurrent.futures.ThreadPoolExecutor() as executor:
                    future = executor.submit(asyncio.run, self.search_async(query, k))
                    return future.result()
            else:
                return loop.run_until_complete(self.search_async(query, k))
        except RuntimeError:
            return asyncio.run(self.search_async(query, k))

    def save(self):
        """Save the vector store to disk."""
        if not self.index:
            return

        try:
            index_file = os.path.join(self.db_path, "faiss.index")
            docs_file = os.path.join(self.db_path, "documents.pkl")
            embeddings_file = os.path.join(self.db_path, "embeddings.pkl")
            index_map_file = os.path.join(self.db_path, "doc_id_to_index.pkl")

            # Save FAISS index
            faiss.write_index(self.index, index_file)

            # Save documents
            with open(docs_file, "wb") as f:
                pickle.dump(self.documents, f)

            # Save embeddings
            with open(embeddings_file, "wb") as f:
                pickle.dump(self.embeddings, f)

            # Save document ID to index mapping
            with open(index_map_file, "wb") as f:
                pickle.dump(self.doc_id_to_index, f)

            logger.info(f"Saved vector store with {len(self.documents)} documents")
        except Exception as e:
            logger.error(f"Error saving vector store: {e}")

    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector store."""
        return {
            "total_documents": len(self.documents),
            "index_size": self.index.ntotal if self.index else 0,
            "dimension": self.dimension,
            "embedding_model": settings.EMBEDDING_MODEL,
        }

    def delete_document(self, doc_id: str) -> bool:
        """Delete a document from the vector store."""
        # Note: FAISS doesn't support deletion well, so we'd need to rebuild
        # For now, this is a placeholder
        logger.warning("Document deletion not fully implemented with FAISS")
        return False

    def close(self):
        """Close the vector store and cleanup resources."""
        self.executor.shutdown(wait=True)

    def get_document_by_id(self, doc_id: str) -> Optional[Dict[str, Any]]:
        """Get a document by its ID."""
        index = self.doc_id_to_index.get(doc_id)
        if index is not None and index < len(self.documents):
            return self.documents[index].copy()
        return None


# Global instance
vector_store = VectorStore()
