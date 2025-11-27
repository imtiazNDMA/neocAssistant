"""
Chat endpoints for RAG-based conversations.
"""

from fastapi import APIRouter, HTTPException
from typing import Optional, List
from pydantic import BaseModel
from loguru import logger
from core.container import container
from agents.disaster_agent import PakistanDisasterAgent

router = APIRouter()


class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    context: Optional[dict] = None
    stream: bool = False
    use_memory: bool = True
    conversation_history: Optional[List[dict]] = None


class ChatResponse(BaseModel):
    response: str
    session_id: str
    sources: Optional[List[dict]] = None
    context: Optional[dict] = None
    session_summary: Optional[dict] = None


@router.post("/", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Process chat message with RAG context and agent memory."""
    try:
        agent = PakistanDisasterAgent(rag_pipeline=container.rag_pipeline)
        result = await agent.process_message(
            message=request.message,
            session_id=request.session_id,
            user_context=request.context,
            stream=request.stream,
        )

        return ChatResponse(
            response=result["response"],
            session_id=result["session_id"],
            sources=result.get("sources", []),
            context=result.get("context"),
            session_summary=result.get("session_summary"),
        )

    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """Get chat session history."""
    try:
        agent = PakistanDisasterAgent(rag_pipeline=container.rag_pipeline)
        session = await agent.get_session(session_id)
        if not session:
            raise HTTPException(status_code=404, detail="Session not found")
        return session
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting session {session_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/sessions")
async def list_sessions(user_id: Optional[str] = None):
    """List all chat sessions."""
    try:
        agent = PakistanDisasterAgent(rag_pipeline=container.rag_pipeline)
        sessions = await agent.list_sessions(user_id)
        return {"sessions": sessions}
    except Exception as e:
        logger.error(f"Error listing sessions: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a chat session."""
    try:
        # TODO: Implement session deletion in disaster_agent
        return {"message": f"Session {session_id} deleted"}
    except Exception as e:
        logger.error(f"Error deleting session {session_id}: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
async def get_agent_stats():
    """Get agent system statistics."""
    try:
        agent = PakistanDisasterAgent(rag_pipeline=container.rag_pipeline)
        stats = agent.get_agent_stats()
        return stats
    except Exception as e:
        logger.error(f"Error getting agent stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))
