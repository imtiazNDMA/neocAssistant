"""
Document ingestion service for processing disaster management knowledge.
"""

from typing import List, Dict, Any, Optional, Union
from pathlib import Path
import PyPDF2
import docx
from loguru import logger
from core.config import settings
from .rag_pipeline import rag_pipeline


class DocumentIngestionService:
    """Service for ingesting and processing documents into the knowledge base."""

    def __init__(self):
        self.upload_dir = Path(settings.UPLOAD_DIR)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.supported_formats = {".txt", ".pdf", ".docx", ".md"}

    async def ingest_file(
        self,
        file_path: Union[str, Path],
        metadata: Optional[Dict[str, Any]] = None,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ) -> Dict[str, Any]:
        """Ingest a single file into the knowledge base."""
        try:
            file_path = Path(file_path)

            if not file_path.exists():
                raise FileNotFoundError(f"File not found: {file_path}")

            if file_path.suffix.lower() not in self.supported_formats:
                raise ValueError(f"Unsupported file format: {file_path.suffix}")

            # Extract text from file
            text = await self._extract_text(file_path)

            if not text.strip():
                raise ValueError("No text content found in file")

            # Split text into chunks
            chunks = self._chunk_text(text, chunk_size, chunk_overlap)

            # Prepare metadata for chunks
            chunk_metadata = []
            for i, chunk in enumerate(chunks):
                chunk_meta = {
                    "source_file": str(file_path.name),
                    "file_type": file_path.suffix.lower(),
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                    "file_size": file_path.stat().st_size,
                }

                # Add custom metadata if provided
                if metadata:
                    chunk_meta.update(metadata)

                chunk_metadata.append(chunk_meta)

            # Add to RAG pipeline
            doc_ids = await rag_pipeline.add_knowledge(chunks, chunk_metadata)

            result = {
                "status": "success",
                "file_path": str(file_path),
                "chunks_processed": len(chunks),
                "document_ids": doc_ids,
                "metadata": chunk_metadata[0] if chunk_metadata else {},
            }

            logger.info(f"Successfully ingested {file_path}: {len(chunks)} chunks")
            return result

        except Exception as e:
            logger.error(f"Error ingesting file {file_path}: {e}")
            return {"status": "error", "file_path": str(file_path), "error": str(e)}

    async def ingest_text(
        self,
        text: str,
        metadata: Optional[Dict[str, Any]] = None,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ) -> Dict[str, Any]:
        """Ingest raw text into the knowledge base."""
        try:
            if not text.strip():
                raise ValueError("Empty text provided")

            # Split text into chunks
            chunks = self._chunk_text(text, chunk_size, chunk_overlap)

            # Prepare metadata
            chunk_metadata = []
            for i, chunk in enumerate(chunks):
                chunk_meta = {
                    "source": "direct_text_input",
                    "chunk_index": i,
                    "total_chunks": len(chunks),
                    "text_length": len(text),
                }

                if metadata:
                    chunk_meta.update(metadata)

                chunk_metadata.append(chunk_meta)

            # Add to RAG pipeline
            doc_ids = await rag_pipeline.add_knowledge(chunks, chunk_metadata)

            result = {
                "status": "success",
                "chunks_processed": len(chunks),
                "document_ids": doc_ids,
                "metadata": chunk_metadata[0] if chunk_metadata else {},
            }

            logger.info(f"Successfully ingested text: {len(chunks)} chunks")
            return result

        except Exception as e:
            logger.error(f"Error ingesting text: {e}")
            return {"status": "error", "error": str(e)}

    async def _extract_text(self, file_path: Path) -> str:
        """Extract text from different file formats."""
        suffix = file_path.suffix.lower()

        try:
            if suffix == ".txt":
                return await self._extract_from_txt(file_path)
            elif suffix == ".pdf":
                return await self._extract_from_pdf(file_path)
            elif suffix == ".docx":
                return await self._extract_from_docx(file_path)
            elif suffix == ".md":
                return await self._extract_from_txt(file_path)
            else:
                raise ValueError(f"Unsupported file format: {suffix}")

        except Exception as e:
            logger.error(f"Error extracting text from {file_path}: {e}")
            raise

    async def _extract_from_txt(self, file_path: Path) -> str:
        """Extract text from TXT files."""
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()
        except UnicodeDecodeError:
            # Try with different encoding
            with open(file_path, "r", encoding="latin-1") as f:
                return f.read()

    async def _extract_from_pdf(self, file_path: Path) -> str:
        """Extract text from PDF files."""
        text = ""
        try:
            with open(file_path, "rb") as file:
                pdf_reader = PyPDF2.PdfReader(file)
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\\n"
            return text
        except Exception as e:
            logger.error(f"Error extracting PDF text: {e}")
            raise

    async def _extract_from_docx(self, file_path: Path) -> str:
        """Extract text from DOCX files."""
        try:
            doc = docx.Document(file_path)
            text = ""
            for paragraph in doc.paragraphs:
                text += paragraph.text + "\\n"
            return text
        except Exception as e:
            logger.error(f"Error extracting DOCX text: {e}")
            raise

    def _chunk_text(self, text: str, chunk_size: int, chunk_overlap: int) -> List[str]:
        """Split text into overlapping chunks."""
        if len(text) <= chunk_size:
            return [text]

        chunks = []
        start = 0

        while start < len(text):
            end = start + chunk_size

            # Try to break at sentence or paragraph boundaries
            if end < len(text):
                # Look for sentence endings
                sentence_end = text.rfind(".", start, end)
                if sentence_end > start + chunk_size // 2:
                    end = sentence_end + 1
                else:
                    # Look for paragraph endings
                    paragraph_end = text.rfind("\\n", start, end)
                    if paragraph_end > start + chunk_size // 2:
                        end = paragraph_end + 1

            chunk = text[start:end].strip()
            if chunk:
                chunks.append(chunk)

            start = end - chunk_overlap if end > chunk_overlap else end + 1

            # Avoid infinite loops
            if start >= len(text):
                break

        return chunks

    def get_supported_formats(self) -> List[str]:
        """Get list of supported file formats."""
        return list(self.supported_formats)

    async def get_ingestion_stats(self) -> Dict[str, Any]:
        """Get statistics about ingested documents."""
        return rag_pipeline.get_knowledge_stats()


# Global instance
document_ingestion = DocumentIngestionService()
