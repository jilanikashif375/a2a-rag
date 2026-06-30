import asyncio
import functools

from llama_index.llms.ollama import Ollama

from shared.a2a.base_agent import BaseA2AAgent
from shared.a2a.models import *

from shared.config import LLM_MODEL, OLLAMA_BASE_URL, OLLAMA_MAX_CONCURRENT

llm = Ollama(
    model=LLM_MODEL,
    base_url=OLLAMA_BASE_URL,
    request_timeout=120.0
)

_ollama_semaphore = asyncio.Semaphore(OLLAMA_MAX_CONCURRENT)

async def _complete(prompt: str) -> str:
    loop = asyncio.get_running_loop()
    async with _ollama_semaphore:
        response = await loop.run_in_executor(
            None, functools.partial(llm.complete, prompt)
        )
    return str(response)

class ReasoningAgent(BaseA2AAgent):

    async def process_message(self, message: A2AMessage):

        query = message.payload["query"]

        context = message.payload.get("context", "")

        if not context or not context.strip():

            return A2AResponse(
                status="success",
                sender="reasoning_agent",
                receiver=message.sender,
                result={
                    "answer": "I don't have enough information to answer this question."
                }
            )

        prompt = f"""
        You are an enterprise RAG assistant.

        Answer ONLY from the context below.
        If the answer is not in the context, say you don't know.

        Context:
        {context}

        Question:
        {query}
        """

        answer = await _complete(prompt)

        return A2AResponse(
            status="success",
            sender="reasoning_agent",
            receiver=message.sender,
            result={
                "answer": answer
            }
        )

agent = ReasoningAgent("reasoning_agent")

app = agent.app
