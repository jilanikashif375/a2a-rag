from llama_index.core import VectorStoreIndex
from llama_index.core import SimpleDirectoryReader
from llama_index.embeddings.ollama import OllamaEmbedding
from llama_index.vector_stores.chroma import ChromaVectorStore
from llama_index.core import StorageContext

import chromadb
import os
import shutil

from shared.config import (
    EMBED_MODEL,
    OLLAMA_BASE_URL,
    CHROMA_DB_PATH,
    COLLECTION_NAME,
    CACHE_DB_PATH,
)
from shared.cache import cache_clear

embed_model = OllamaEmbedding(
    model_name=EMBED_MODEL,
    base_url=OLLAMA_BASE_URL
)

documents = SimpleDirectoryReader("./data").load_data()

if os.path.exists(CHROMA_DB_PATH):
    shutil.rmtree(CHROMA_DB_PATH)

chroma_client = chromadb.PersistentClient(
    path=CHROMA_DB_PATH
)

chroma_collection = chroma_client.get_or_create_collection(
    COLLECTION_NAME
)

vector_store = ChromaVectorStore(
    chroma_collection=chroma_collection
)

storage_context = StorageContext.from_defaults(
    vector_store=vector_store
)

index = VectorStoreIndex.from_documents(
    documents,
    storage_context=storage_context,
    embed_model=embed_model
)

cache_clear(CACHE_DB_PATH)

print("Documents ingested successfully. Cache cleared.")