import asyncio
import websockets
import json


async def test_websocket():
    uri = "ws://localhost:8001/ws/chat"
    try:
        async with websockets.connect(uri) as websocket:
            print("Connected to WebSocket")

            # Send a test message
            test_message = {
                "message": "Hello, this is a test message",
                "location": "Islamabad",
                "disaster_type": "earthquake",
                "severity": "high",
            }

            await websocket.send(json.dumps(test_message))
            print("Sent test message")

            # Receive responses
            try:
                response_count = 0
                while response_count < 2:  # Expect status + response
                    response = await asyncio.wait_for(websocket.recv(), timeout=10.0)
                    print(f"Received {response_count + 1}: {response}")
                    response_count += 1
                print("Received all expected messages")
            except asyncio.TimeoutError:
                print(f"Timeout waiting for response {response_count + 1}")

    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    asyncio.run(test_websocket())
