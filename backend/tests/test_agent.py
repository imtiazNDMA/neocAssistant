import asyncio
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from core.container import container
from agents.disaster_agent import PakistanDisasterAgent


async def test_agent():
    # Initialize container
    await container.initialize()

    print(f"Container initialized: {container.is_initialized}")
    print(f"RAG pipeline available: {container.rag_pipeline is not None}")

    # Create agent
    agent = PakistanDisasterAgent(rag_pipeline=container.rag_pipeline)

    try:
        # Test Ollama service directly first
        print("Testing Ollama service directly...")
        ollama_response = await container.ollama_service.generate_response(
            "Hello, how are you?"
        )
        print(f"Ollama response: {ollama_response}")

        # Test message processing
        print("Testing agent...")
        response = await agent.process_message(
            "Hello, this is a test message",
            user_context={
                "location": "Islamabad",
                "disaster_type": "earthquake",
                "severity": "high",
            },
        )
        print(f"Agent response: {response}")

    except Exception as e:
        print(f"Error: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_agent())
