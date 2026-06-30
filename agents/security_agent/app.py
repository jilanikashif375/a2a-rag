from shared.a2a.base_agent import BaseA2AAgent
from shared.a2a.models import *

BLOCKED = [
    "ignore previous instructions",
    "system prompt",
    "jailbreak"
]

class SecurityAgent(BaseA2AAgent):

    async def process_message(self, message: A2AMessage):

        query = message.payload["query"].lower()

        for item in BLOCKED:

            if item in query:

                return A2AResponse(
                    status="blocked",
                    sender="security_agent",
                    receiver=message.sender,
                    result={
                        "reason": "malicious_query"
                    }
                )

        return A2AResponse(
            status="safe",
            sender="security_agent",
            receiver=message.sender,
            result={}
        )

agent = SecurityAgent("security_agent")

app = agent.app