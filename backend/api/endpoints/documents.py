"""
Document management endpoints for knowledge base.
"""

from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from typing import Optional, Dict, Any
from pydantic import BaseModel
from loguru import logger
import os
import tempfile
from pathlib import Path
from core.container import container

router = APIRouter()


class DocumentResponse(BaseModel):
    id: str
    filename: str
    status: str
    chunks_processed: Optional[int] = None
    metadata: Optional[Dict[str, Any]] = None


class TextIngestionRequest(BaseModel):
    text: str
    metadata: Optional[Dict[str, Any]] = None
    chunk_size: Optional[int] = 1000
    chunk_overlap: Optional[int] = 200


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    category: Optional[str] = Form(None),
    priority: Optional[str] = Form("medium"),
    disaster_type: Optional[str] = Form(None),
):
    """Upload and process a document for the knowledge base."""
    try:
        # Validate file
        if not file.filename:
            raise HTTPException(status_code=400, detail="No file provided")

        file_extension = Path(file.filename).suffix.lower()
        if file_extension not in container.document_ingestion.get_supported_formats():
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported file format. Supported: {container.document_ingestion.get_supported_formats()}",
            )

        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(
            delete=False, suffix=file_extension
        ) as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_file_path = temp_file.name

        try:
            # Prepare metadata
            metadata = {
                "original_filename": file.filename,
                "file_size": len(content),
                "upload_time": str(Path(temp_file_path).stat().st_mtime),
            }

            if category:
                metadata["category"] = category
            if priority:
                metadata["priority"] = priority
            if disaster_type:
                metadata["disaster_type"] = disaster_type

            # Ingest document
            result = await container.document_ingestion.ingest_file(
                temp_file_path, metadata
            )

            if result["status"] == "error":
                raise HTTPException(status_code=500, detail=result["error"])

            return DocumentResponse(
                id=result["document_ids"][0] if result["document_ids"] else "unknown",
                filename=file.filename,
                status="success",
                chunks_processed=result["chunks_processed"],
                metadata=result.get("metadata", {}),
            )

        finally:
            # Clean up temporary file
            if os.path.exists(temp_file_path):
                os.unlink(temp_file_path)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error uploading document {file.filename}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/ingest-text", response_model=DocumentResponse)
async def ingest_text(request: TextIngestionRequest):
    """Ingest raw text into the knowledge base."""
    try:
        result = await container.document_ingestion.ingest_text(
            request.text, request.metadata, request.chunk_size, request.chunk_overlap
        )

        if result["status"] == "error":
            raise HTTPException(status_code=500, detail=result["error"])

        return DocumentResponse(
            id=result["document_ids"][0] if result["document_ids"] else "unknown",
            filename="direct_text_input",
            status="success",
            chunks_processed=result["chunks_processed"],
            metadata=result.get("metadata", {}),
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error ingesting text: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_knowledge_stats():
    """Get knowledge base statistics."""
    try:
        stats = await container.document_ingestion.get_ingestion_stats()
        return stats
    except Exception as e:
        logger.error(f"Error getting knowledge stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/search")
async def search_knowledge(
    query: str,
    k: Optional[int] = 10,
    category: Optional[str] = None,
    disaster_type: Optional[str] = None,
):
    """Search the knowledge base."""
    try:
        results = await container.rag_pipeline.search_knowledge(query, k)

        # Filter results if category or disaster_type specified
        if category or disaster_type:
            filtered_results = []
            for result in results:
                metadata = result.get("metadata", {})
                if category and metadata.get("category") != category:
                    continue
                if disaster_type and metadata.get("disaster_type") != disaster_type:
                    continue
                filtered_results.append(result)
            results = filtered_results

        return {"query": query, "results": results, "total": len(results)}

    except Exception as e:
        logger.error(f"Error searching knowledge: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/categories")
async def get_categories():
    """Get available document categories."""
    try:
        # This is a placeholder - in a real implementation, you'd extract this from the knowledge base
        categories = [
            "earthquake",
            "flood",
            "hurricane",
            "wildfire",
            "tornado",
            "preparedness",
            "response",
            "recovery",
            "mitigation",
            "training",
            "communication",
            "health",
            "infrastructure",
        ]
        return {"categories": categories}
    except Exception as e:
        logger.error(f"Error getting categories: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/")
async def list_documents(
    category: Optional[str] = None,
    disaster_type: Optional[str] = None,
    limit: Optional[int] = 50,
):
    """List processed documents (placeholder implementation)."""
    try:
        # This is a simplified implementation
        # In a real system, you'd query the vector store for document metadata
        stats = await container.document_ingestion.get_ingestion_stats()

        return {
            "documents": [],  # Would contain actual document list
            "total_documents": stats.get("total_documents", 0),
            "filters": {
                "category": category,
                "disaster_type": disaster_type,
                "limit": limit,
            },
        }

    except Exception as e:
        logger.error(f"Error listing documents: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/{document_id}")
async def delete_document(document_id: str):
    """Delete a document from the knowledge base."""
    try:
        # TODO: Implement document deletion in vector store
        # This would require removing specific document chunks from the FAISS index
        logger.warning(f"Document deletion not fully implemented for ID: {document_id}")
        return {
            "message": f"Document {document_id} deletion requested (not fully implemented)"
        }

    except Exception as e:
        logger.error(f"Error deleting document {document_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))
