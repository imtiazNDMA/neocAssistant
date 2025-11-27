"""
Main FastAPI application for neocGPT disaster management RAG system.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi import WebSocket, WebSocketDisconnect
from loguru import logger
import json
import asyncio
import sys
import os

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from api.endpoints import router as api_router
from core.config import settings
from core.container import container, lifespan_container
from agents.disaster_agent import PakistanDisasterAgent

app = FastAPI(
    title="neocGPT - Disaster Management RAG System",
    description="Context-aware Chat System for N.E.O.C",
    version="0.1.0",
)

# Configure CORS
# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_HOSTS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
# app.include_router(api_router, prefix="/api/v1")


# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)


manager = ConnectionManager()


# @app.on_event("startup")
# async def startup_event():
#     logger.info("neocGPT server starting up...")
#     # Container initialization is handled by lifespan


# @app.on_event("shutdown")
# async def shutdown_event():
#     logger.info("neocGPT server shutting down...")
#     # Container cleanup is handled by lifespan


@app.get("/")
async def root():
    return {"message": "neocGPT - Disaster Management RAG System", "status": "active"}


@app.get("/health")
def health_check():
    return {"status": "healthy", "version": "0.1.0"}


@app.post("/test-agent")
async def test_agent_endpoint(request_data: dict):
    """Test endpoint for enhanced agent with ReAct loop and tool integration."""
    try:
        from agents.enhanced_disaster_agent import enhanced_disaster_agent
        from core.container import container

        response = await enhanced_disaster_agent.process_message(
            request_data.get("message", ""),
            session_id=request_data.get("session_id"),
            user_context={
                "location": request_data.get("location", ""),
                "disaster_type": request_data.get("disaster_type", ""),
                "severity": request_data.get("severity", ""),
            },
        )

        return {
            "success": True,
            "response": response["response"],
            "session_id": response["session_id"],
            "reasoning_steps": response.get("reasoning_steps", []),
            "tools_used": response.get("tools_used", []),
            "confidence": response.get("confidence", 0.7),
            "session_summary": response.get("session_summary", {})
        }

    except Exception as e:
        logger.error(f"Test agent error: {e}")
        import traceback
        logger.error(f"Traceback: {traceback.format_exc()}")
        return {"success": False, "error": str(e)}


@app.websocket("/ws/chat")
async def websocket_chat(websocket: WebSocket):
    try:
        await manager.connect(websocket)

        # Simple response without agent
        agent = None

        while True:
            # Receive message from client
            data = await websocket.receive_text()
            message_data = json.loads(data)

            logger.info(f"Received message: {message_data}")

            # Send response
            await websocket.send_text(
                '{"type": "response", "message": "Test response from server"}'
            )

            # Small delay
            await asyncio.sleep(0.1)

            # Send immediate response
            await websocket.send_text(
                '{"type": "response", "message": "Test response from server"}'
            )

            # Process the message
            try:
                logger.info("Starting message processing...")

                # Send a simple test response first
                test_response = {
                    "type": "response",
                    "message": "Test response from server",
                    "sources": [],
                    "context": {},
                }
                await manager.send_personal_message(
                    json.dumps(test_response), websocket
                )
                logger.info("Test response sent")

            except Exception as e:
                logger.error(f"Error: {e}")
                import traceback

                logger.error(f"Traceback: {traceback.format_exc()}")
                await manager.send_personal_message(
                    json.dumps(
                        {
                            "type": "error",
                            "message": "Error occurred.",
                        }
                    ),
                    websocket,
                )
                logger.info(
                    f"Message processed successfully: {response.get('response', '')[:100]}..."
                )

                # Send response
                response_data = {
                    "type": "response",
                    "message": response["response"],
                    "sources": response.get("sources", []),
                    "context": response.get("context", {}),
                }
                logger.info(f"Sending response: {response_data['message'][:100]}...")
                await manager.send_personal_message(
                    json.dumps(response_data), websocket
                )
                logger.info("Response sent successfully")

            except Exception as e:
                logger.error(f"Error processing message: {e}")
                import traceback

                logger.error(f"Traceback: {traceback.format_exc()}")
                await manager.send_personal_message(
                    json.dumps(
                        {
                            "type": "error",
                            "message": "Sorry, I encountered an error while processing your request.",
                        }
                    ),
                    websocket,
                )

    except WebSocketDisconnect:
        manager.disconnect(websocket)
        logger.info("WebSocket client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        import traceback

        logger.error(f"WebSocket traceback: {traceback.format_exc()}")
        try:
            await manager.send_personal_message(
                json.dumps(
                    {
                        "type": "error",
                        "message": "WebSocket connection error.",
                    }
                ),
                websocket,
            )
        except:
            pass


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8001)
