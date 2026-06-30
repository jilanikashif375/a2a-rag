OLLAMA_BASE_URL = "http://localhost:11434"

CHROMA_DB_PATH = "./vectorstore"

COLLECTION_NAME = "rag_collection"

LLM_MODEL = "granite4:latest"

EMBED_MODEL = "granite-embedding:30m"

CACHE_DB_PATH = "./cache.sqlite3"

CACHE_TTL_RETRIEVAL = 3600

CACHE_TTL_REASONING = 3600

OLLAMA_MAX_CONCURRENT = 2

RATE_LIMIT = "100/minute"

API_KEYS = []

SEMANTIC_CACHE_THRESHOLD = 0.85