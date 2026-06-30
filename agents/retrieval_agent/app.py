from llama_index.core import VectorStoreIndex
from llama_index.core import Settings
from llama_index.llms.ollama import Ollama
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.core import StorageContext

import chromadb

from shared.a2a.base_agent import BaseA2AAgent
from shared.a2a.models import *

from shared.config import (
    EMBED_MODEL,
    OLLAMA_BASE_URL,
    CHROMA_DB_PATH,
    COLLECTION_NAME,
    LLM_MODEL
)

embed_model = OllamaEmbedding(
    model_name=EMBED_MODEL,
    base_url=OLLAMA_BASE_URL
)

llm = Ollama(
    model=LLM_MODEL,
    base_url=OLLAMA_BASE_URL,
    request_timeout=120.0
)

Settings.embed_model = embed_model
Settings.llm = llm

chroma_client = chromadb.PersistentClient(
    path=CHROMA_DB_PATH
)

collection = chroma_client.get_or_create_collection(
    COLLECTION_NAME
)

vector_store = ChromaVectorStore(
    chroma_collection=collection
)

index = VectorStoreIndex.from_vector_store(
    vector_store=vector_store,
    embed_model=embed_model
)

query_engine = index.as_query_engine(
    similarity_top_k=5
)

class RetrievalAgent(BaseA2AAgent):

    async def process_message(self, message: A2AMessage):

        query = message.payload["query"]

        response = query_engine.query(query)

        return A2AResponse(
            status="success",
            sender="retrieval_agent",
            receiver=message.sender,
            result={
                "context": str(response)
            }
        )

agent = RetrievalAgent("retrieval_agent")

app = agent.app