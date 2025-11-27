import asyncio
import sys
import os

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "backend"))

from services.ollama_service import OllamaService


async def test_ollama():
    service = OllamaService()
    try:
        # Test connection
        connected = await service.check_connection()
        print(f"Ollama connected: {connected}")

        if connected:
            # Test simple response
            response = await service.generate_response("Hello, how are you?")
            print(f"Response: {response}")

    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    asyncio.run(test_ollama())
