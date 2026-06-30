# A2A-RAG

A multi-agent RAG (Retrieval-Augmented Generation) system powered by Google's Agent-to-Agent (A2A) protocol. Four specialized micro-agents coordinate via HTTP to answer questions about your documents — completely local, no cloud dependencies.

## Architecture

```
User → Gateway Agent → Security Agent → Retrieval Agent → ChromaDB → Reasoning Agent → Ollama
```

Each agent runs as an independent FastAPI server:

| Agent | Port | Role |
|-------|------|------|
| **Gateway** | 8000 | Front door: auth, rate limiting, caching, orchestration |
| **Security** | 8003 | Prompt injection detection |
| **Retrieval** | 8001 | Vector search over document chunks (ChromaDB) |
| **Reasoning** | 8002 | LLM-powered answer generation (Ollama) |

## Quick Start

```bash
# Prerequisites: Ollama running with required models
ollama pull granite4:latest
ollama pull granite-embedding:30m

# Install dependencies
pip install -r requirements.txt

# Ingest a document (PDF → vector store)
python -m agents.retrieval_agent.ingest

# Start all agents
./start_servers.sh

# Ask a question
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"query":"What are the key deadlines?"}'
```

## Features

- **A2A protocol** — agents communicate via typed JSON messages over HTTP
- **Semantic cache** — reuses context from similar past questions (embedding similarity ≥ 0.85)
- **Exact cache** — reuses final answers for identical query + context pairs
- **Rate limiting** — configurable (default: 100 req/min per IP)
- **API key auth** — optional, configured via `API_KEYS` in `shared/config.py`
- **Concurrency control** — max 2 concurrent LLM calls to prevent Ollama overload
- **Multi-worker** — each agent runs 4 workers (configurable in `start_servers.sh`)
- **Docker** — `docker-compose up --build` to run everything

## Project Structure

```
├── agents/
│   ├── gateway_agent/         # Orchestrator (port 8000)
│   ├── security_agent/        # Prompt injection guard (port 8003)
│   ├── retrieval_agent/       # Vector store query (port 8001)
│   │   └── ingest.py          # PDF → ChromaDB pipeline
│   └── reasoning_agent/       # LLM answer generation (port 8002)
├── shared/
│   ├── config.py              # All configuration in one place
│   ├── models.py              # Gateway API types
│   ├── cache.py               # SQLite semantic + exact cache
│   ├── auth.py                # API key middleware
│   └── a2a/                   # Agent-to-Agent protocol
│       ├── models.py          # A2A message/response types
│       ├── base_agent.py      # Base class for all agents
│       ├── messaging.py       # HTTP dispatcher
│       └── registry.py        # Agent URL registry
├── data/                      # Place PDFs here for ingestion
├── vectorstore/               # ChromaDB data (auto-created)
├── docker-compose.yml
├── start_servers.sh
└── stop_servers.sh
```

## Configuration

All settings in `shared/config.py`:

| Variable | Default | Description |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Ollama endpoint |
| `LLM_MODEL` | `granite4:latest` | Model for answer generation |
| `EMBED_MODEL` | `granite-embedding:30m` | Model for embeddings |
| `RATE_LIMIT` | `100/minute` | Max requests per user |
| `API_KEYS` | `[]` | Valid keys (empty = no auth) |
| `SEMANTIC_CACHE_THRESHOLD` | `0.85` | Similarity threshold for cache |
| `OLLAMA_MAX_CONCURRENT` | `2` | Max simultaneous LLM calls |

## After Updating a Document

```bash
python -m agents.retrieval_agent.ingest
```

This rebuilds the vector store and clears stale caches.
