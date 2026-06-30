import httpx

from shared.a2a.models import A2AMessage
from shared.a2a.registry import AGENT_REGISTRY

async def send_message(message: A2AMessage):

    receiver_url = AGENT_REGISTRY[message.receiver]

    try:

        async with httpx.AsyncClient(timeout=120.0) as client:

            response = await client.post(
                f"{receiver_url}/a2a",
                json=message.model_dump()
            )

            response.raise_for_status()

            return response.json()

    except httpx.HTTPStatusError as e:

        return {
            "status": "error",
            "sender": message.receiver,
            "receiver": message.sender,
            "result": {"error": f"HTTP {e.response.status_code}"}
        }

    except httpx.RequestError as e:

        return {
            "status": "error",
            "sender": message.receiver,
            "receiver": message.sender,
            "result": {"error": f"Connection failed: {e}"}
        }