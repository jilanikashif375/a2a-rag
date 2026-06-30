from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

from shared.a2a.models import *
from shared.a2a.messaging import send_message
from shared.auth import APIKeyMiddleware
from shared.cache import exact_get, exact_set, semantic_get, semantic_set
from shared.config import (
    CACHE_DB_PATH, CACHE_TTL_RETRIEVAL, CACHE_TTL_REASONING, RATE_LIMIT
)

class ChatRequest(BaseModel):
    query: str

limiter = Limiter(key_func=get_remote_address)

app = FastAPI()

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(APIKeyMiddleware)

@app.post("/chat")
@limiter.limit(RATE_LIMIT)
async def chat(request: Request, body: ChatRequest):

    query = body.query

    cached = await semantic_get(CACHE_DB_PATH, "retrieval", query)
    if cached is not None:
        context = cached
    else:
        retrieval_message = A2AMessage(
            sender="gateway_agent",
            receiver="retrieval_agent",
            task_type="retrieve_context",
            payload={"query": query}
        )

        retrieval_response = await send_message(retrieval_message)

        if retrieval_response["status"] != "success":
            raise HTTPException(
                status_code=502,
                detail="Retrieval agent failed"
            )

        context = retrieval_response["result"]["context"]
        await semantic_set(CACHE_DB_PATH, "retrieval", query, context, CACHE_TTL_RETRIEVAL)

    security_message = A2AMessage(
        sender="gateway_agent",
        receiver="security_agent",
        task_type="security_validation",
        payload={"query": query}
    )

    security_response = await send_message(security_message)

    if security_response["status"] != "safe":
        raise HTTPException(
            status_code=400,
            detail="Blocked by security agent"
        )

    cached = exact_get(CACHE_DB_PATH, "reasoning", query, context)
    if cached is not None:
        return cached

    reasoning_message = A2AMessage(
        sender="gateway_agent",
        receiver="reasoning_agent",
        task_type="generate_answer",
        payload={
            "query": query,
            "context": context
        }
    )

    reasoning_response = await send_message(reasoning_message)

    if reasoning_response["status"] != "success":
        raise HTTPException(
            status_code=502,
            detail="Reasoning agent failed"
        )

    exact_set(CACHE_DB_PATH, CACHE_TTL_REASONING, reasoning_response, "reasoning", query, context)

    return reasoning_response
