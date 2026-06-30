# Architecture Guide

A beginner-friendly guide to understanding this project — what it does, how it works, and how the code is organized.

---

## Table of Contents

1. [What Does This Project Do?](#1-what-does-this-project-do)
2. [Key Concepts (Explained Simply)](#2-key-concepts-explained-simply)
3. [The Big Picture](#3-the-big-picture)
4. [Project Structure (File by File)](#4-project-structure-file-by-file)
5. [Step-by-Step: What Happens When You Ask a Question](#5-step-by-step-what-happens-when-you-ask-a-question)
6. [Meet the Agents](#6-meet-the-agents)
7. [How Agents Talk to Each Other (A2A Protocol)](#7-how-agents-talk-to-each-other-a2a-protocol)
8. [Production Features](#8-production-features)
9. [How to Run Everything](#9-how-to-run-everything)
10. [Configuration Reference](#10-configuration-reference)
11. [Glossary](#11-glossary)

---

## 1. What Does This Project Do?

This is a **Question-Answering system** powered by AI. You give it a document (like a PDF), and then you can ask questions about that document in plain English.

**Example:**
```
You:  "What are the key deadlines in this contract?"
System: "The key deadline is July 1, 2025 for submitting the pricing proposal."
```

The system uses **4 mini-servers (called "agents")** that each handle one specific job. They work together like an assembly line to answer your question.

---

## 2. Key Concepts (Explained Simply)

| Term | What It Means | Analogy |
|------|---------------|---------|
| **Agent** | A small program that does one job well. Each agent runs as its own web server. | A worker on an assembly line |
| **LLM** | The AI brain that reads text and writes answers. We use Ollama running `granite4:latest`. | A very smart reader + writer |
| **Embedding** | Turning text into a list of numbers (a "vector") that captures its meaning. | A fingerprint for text |
| **Vector Store** | A database that stores these number-lists and finds similar ones. We use ChromaDB. | A library that finds books by meaning, not title |
| **RAG** | Retrieval-Augmented Generation = first find relevant info, then ask the AI to answer using only that info. | Open the textbook to the right page before answering |
| **A2A** | Agent-to-Agent = how the 4 servers talk to each other. | Passing a baton in a relay race |
| **Semantic Cache** | Remembering past answers. If a new question means the same thing as an old one, reuse the old answer. | Short-term memory |
| **Rate Limiting** | Limiting how many questions a user can ask per minute. | A bouncer at a club |

---

## 3. The Big Picture

```
                    ┌─────────────────────────────────────┐
                    │         YOU (the user)               │
                    │   curl / Postman / Web app           │
                    │   POST /chat  {"query":"..."}       │
                    └──────────────┬──────────────────────┘
                                   │
                                   ▼
                    ┌─────────────────────────────────────┐
                    │         GATEWAY AGENT                │
                    │         (port 8000)                  │
                    │                                     │
                    │  This is the "front door".           │
                    │  It receives your question and       │
                    │  coordinates the other 3 agents.     │
                    │                                     │
                    │  It also handles:                    │
                    │  • Rate limiting (⏱️ 100/min)        │
                    │  • API key auth (🔑 optional)        │
                    │  • Caching (💾 SQLite)               │
                    └──┬──────────┬──────────┬─────────────┘
                       │ (1)      │ (2)      │ (3)
                       ▼          ▼          ▼
              ┌────────────┐ ┌────────────┐ ┌────────────┐
              │  SECURITY  │ │ RETRIEVAL  │ │ REASONING  │
              │  :8003     │ │ :8001      │ │ :8002      │
              ├────────────┤ ├────────────┤ ├────────────┤
              │ Checks if  │ │ Searches   │ │ Uses AI to │
              │ your query │ │ the docu-  │ │ write the  │
              │ is a       │ │ ment for   │ │ final      │
              │ prompt     │ │ relevant   │ │ answer     │
              │ injection  │ │ chunks     │ │            │
              │ attack     │ │            │ │            │
              └────────────┘ └──────┬─────┘ └────────────┘
                                   │
                                   ▼
                          ┌────────────────────┐
                          │   CHROMADB         │
                          │   (Vector Store)   │
                          │                    │
                          │  ./vectorstore/    │
                          │  rag_collection    │
                          │  270 chunks        │
                          └────────────────────┘
```

**The pipeline order is always:**
```
Security Check → Retrieve Context → Generate Answer → Return to User
```

---

## 4. Project Structure (File by File)

### Root files (in the main folder)

```
genai-a2a-rag/
│
├── ARCHITECTURE.md          ← You are here! This guide.
├── requirements.txt         ← List of Python packages to install
├── docker-compose.yml       ← For running with Docker (optional)
├── start_servers.sh         ← One command to start all 4 agents
├── stop_servers.sh          ← One command to stop all 4 agents
│
├── data/                    ← 📄 Put your PDF documents here
│   └── Vehicle Ethical Hacking Lastenheft EN_Fab_Digital.pdf
│
├── vectorstore/             ← 🗄️ ChromaDB data (auto-created by ingest)
│   ├── chroma.sqlite3
│   └── <uuid>/
│
├── cache.sqlite3            ← 💾 Auto-created cache file
│
├── shared/                  ← 🔧 Code shared by all agents
│   ├── config.py            ←   Settings (Ollama URL, model names, cache TTL, etc.)
│   ├── models.py            ←   API request/response types for the gateway
│   ├── cache.py             ←   SQLite cache (exact + semantic matching)
│   ├── auth.py              ←   API key authentication middleware
│   └── a2a/                 ←   A2A protocol (how agents talk)
│       ├── models.py        ←     Message format (A2AMessage, A2AResponse)
│       ├── base_agent.py    ←     Base class that all agents inherit from
│       ├── messaging.py     ←     Function to send messages between agents
│       └── registry.py      ←     Map of agent names → URLs
│
└── agents/                  ← 🤖 The 4 agents
    ├── gateway_agent/
    │   ├── app.py           ←   The front door / orchestrator
    │   └── skills.md        ←   Description of this agent's abilities
    │
    ├── security_agent/
    │   ├── app.py           ←   Checks for prompt injection attacks
    │   └── skills.md
    │
    ├── retrieval_agent/
    │   ├── app.py           ←   Searches the vector store for relevant text
    │   ├── ingest.py        ←   Reads PDFs and fills the vector store
    │   └── skills.md
    │
    └── reasoning_agent/
        ├── app.py           ←   Uses the AI (Ollama) to write the final answer
        └── skills.md
```

---

## 5. Step-by-Step: What Happens When You Ask a Question

Here is exactly what happens when you run `curl -X POST ... -d '{"query":"What are the key deadlines?"}'`:

### Step 1: Gateway receives your request

```
YOU → POST /chat {"query":"What are the key deadlines?"}
      ↓
GATEWAY AGENT (port 8000)
```

The gateway:
1. Checks you haven't exceeded the **rate limit** (100 requests/minute by default)
2. Checks your **API key** if one is required
3. Checks the **semantic cache** — has anyone asked something similar recently?
   - *Cache HIT* → jumps straight to cached context (saves ~6 seconds)
   - *Cache MISS* → continues to step 2

### Step 2: Security check

```
GATEWAY → SECURITY AGENT (port 8003)
          "Is this query safe?"
```

The security agent checks if your query contains attack phrases like `"ignore previous instructions"` or `"jailbreak"`.

- ❌ **Blocked** → You get HTTP 400 "Blocked by security agent"
- ✅ **Safe** → Move to step 3

### Step 3: Retrieve relevant context

```
GATEWAY → RETRIEVAL AGENT (port 8001)
          "Find info about: What are the key deadlines?"
                  ↓
RETRIEVAL → CHROMADB (vector store)
            "Find the 5 most similar chunks"
                  ↓
RETRIEVAL ← CHROMADB
            Returns the 5 most relevant text pieces
                  ↓
GATEWAY ← RETRIEVAL
         Returns the combined text ("context")
```

The retrieval agent:
1. Converts your question into an **embedding** (a list of numbers)
2. Searches ChromaDB for the 5 most **similar** chunks of text
3. Returns those chunks as "context"

The gateway saves this context in the **semantic cache** (keyed by your question's embedding).

### Step 4: Generate the answer

```
GATEWAY → REASONING AGENT (port 8002)
          "Here is the context. Here is the question. Write an answer."
                  ↓
REASONING → OLLAMA (AI model granite4:latest)
            "Read this context and answer the question"
                  ↓
REASONING ← OLLAMA
            Returns the generated answer
                  ↓
GATEWAY ← REASONING
         Returns the answer
```

The reasoning agent:
1. Takes the context + your question
2. Sends them to the Ollama AI model with a prompt: "Answer ONLY from the context below..."
3. If the context is empty, it says "I don't have enough information" immediately
4. Returns the AI's answer

The gateway saves the final answer in the **exact cache** (keyed by your question + context).

### Step 5: You get the answer

```
GATEWAY → YOU
         {"answer": "The key deadlines are..."}
```

**Total time:** ~6 seconds (or ~0.8 seconds if cached)

---

## 6. Meet the Agents

Each agent is a small Python file. Let's look at each one.

### 6.1 Gateway Agent (`agents/gateway_agent/app.py`)

**Port:** 8000 | **Job:** Coordinator | **Endpoint:** `POST /chat`

This is the only agent you talk to directly. It's like a receptionist who:
- Takes your question
- Sends it to the right people in the right order
- Handles problems (rate limiting, auth, caching, failures)

**Key code structure:**
```python
@app.post("/chat")
@limiter.limit("100/minute")          # Rate limiting
async def chat(request, body):
    query = body.query

    # 1. Try semantic cache first (returns instantly if similar question asked before)
    context = await semantic_get(..., query)
    if not context:
        context = await call_retrieval_agent(query)   # Slow path: search documents
        await semantic_set(..., query, context)       # Cache the result

    # 2. Check security
    await call_security_agent(query)

    # 3. Try exact cache for final answer
    answer = exact_get(..., query, context)
    if not answer:
        answer = await call_reasoning_agent(query, context)  # Slow path: AI
        exact_set(..., answer)                                # Cache the result

    return answer
```

**What's happening in the background:**
- **Semantic cache:** When you ask "What are the key timelines?" and someone else asks "Give me key timelines", the system recognizes these are the same question (85%+ embedding similarity) and reuses the saved context.
- **Exact cache:** Only reuses the answer if the exact same question + context has been asked before.

### 6.2 Security Agent (`agents/security_agent/app.py`)

**Port:** 8003 | **Job:** Bouncer | **Endpoint:** `POST /a2a`

A tiny guard that checks for attack attempts:

```python
BLOCKED = ["ignore previous instructions", "system prompt", "jailbreak"]

def check(query):
    query = query.lower()
    for bad_phrase in BLOCKED:
        if bad_phrase in query:
            return BLOCKED  # ❌
    return SAFE             # ✅
```

### 6.3 Retrieval Agent (`agents/retrieval_agent/app.py`)

**Port:** 8001 | **Job:** Librarian | **Endpoint:** `POST /a2a`

This agent:
1. Connects to ChromaDB (the vector database)
2. When asked a question, converts it to an embedding
3. Finds the **5 most similar** text chunks in the database
4. Returns the combined text

**Ingestion (`ingest.py`):** Before you can ask questions, you need to fill the database:
```bash
python -m agents.retrieval_agent.ingest
```
This reads `data/*.pdf`, splits it into chunks, converts each chunk to an embedding, and stores everything in ChromaDB. It also clears the old cache so you don't get stale answers.

### 6.4 Reasoning Agent (`agents/reasoning_agent/app.py`)

**Port:** 8002 | **Job:** Writer | **Endpoint:** `POST /a2a`

This agent:
1. Gets the context (from retrieval) + the question (from gateway)
2. If context is empty, immediately says "I don't know" — no AI call wasted
3. Otherwise, sends this **prompt** to Ollama:

```
You are an enterprise RAG assistant.
Answer ONLY from the context below.
If the answer is not in the context, say you don't know.

Context:
[relevant chunks from the document]

Question:
[user's question]
```

4. Returns the AI's answer

**Concurrency control:** Only 2 AI calls can happen at once (configurable). If 10 people ask at the same time, 8 wait in a queue. This prevents Ollama from being overwhelmed.

---

## 7. How Agents Talk to Each Other (A2A Protocol)

Since each agent is its own web server, they need a way to communicate. This is the **A2A (Agent-to-Agent) protocol**.

### The Message Format (`shared/a2a/models.py`)

```python
class A2AMessage:
    message_id: str   # Unique ID for each message
    sender: str       # Who sent it (e.g. "gateway_agent")
    receiver: str     # Who should get it (e.g. "retrieval_agent")
    task_type: str    # What to do (e.g. "retrieve_context")
    payload: dict     # The actual data (e.g. {"query": "..."})
    metadata: dict    # Extra info (optional)

class A2AResponse:
    status: str       # "success", "safe", "blocked", "error"
    sender: str       # Who answered
    receiver: str     # Who asked
    result: dict      # The response data (e.g. {"context": "..."})
```

### The Address Book (`shared/a2a/registry.py`)

```python
AGENT_REGISTRY = {
    "security_agent":  "http://localhost:8003",
    "retrieval_agent": "http://localhost:8001",
    "reasoning_agent": "http://localhost:8002",
}
```

### The Messenger (`shared/a2a/messaging.py`)

```python
async def send_message(message):
    url = AGENT_REGISTRY[message.receiver] + "/a2a"
    response = await httpx.post(url, json=message.model_dump())
    return response.json()
```

It looks up the receiver's URL, sends the message as JSON, and returns the response. If the other agent is down, it returns an error instead of crashing.

### The Blueprint (`shared/a2a/base_agent.py`)

Every agent follows the same pattern:

```python
class BaseA2AAgent:
    def __init__(self, name):
        self.app = FastAPI()
        # Creates two routes:
        #   POST /a2a        → handles incoming messages
        #   GET  /agent-card → describes this agent's skills

    async def process_message(self, message):
        # Each agent overrides this with its own logic
        raise NotImplementedError
```

---

## 8. Production Features

### 8.1 Rate Limiting (`shared/config.py` → `RATE_LIMIT = "100/minute"`)

Each user can send max 100 requests per minute (by IP address). Controlled by the `slowapi` library.

To change: edit `RATE_LIMIT` in `shared/config.py`.

### 8.2 API Key Authentication (`shared/config.py` → `API_KEYS = []`)

By default, no key is needed. To require a key:

```python
# shared/config.py
API_KEYS = ["sk-my-secret-key-123"]
```

Then users must send:
```
curl -H "X-API-Key: sk-my-secret-key-123" ...
```

### 8.3 Semantic Cache (`shared/cache.py`)

Two types of caching to speed up repeated questions:

| Cache Type | How It Works | What It Caches |
|-----------|-------------|----------------|
| **Semantic** | Compares meaning using AI embeddings | Retrieved context (the document chunks) |
| **Exact** | Compares exact text match | Final answer (query + context) |

**How semantic matching works:**
1. Every question is converted to an embedding (a list of ~1000 numbers)
2. "What are key timelines" → `[0.12, -0.45, 0.78, ...]`
3. "Give me key timelines" → `[0.11, -0.44, 0.79, ...]` (very similar numbers!)
4. Cosine similarity = 0.97 (97% similar)
5. If similarity ≥ 0.85, treat as the same question → return cached result

**Threshold:** `SEMANTIC_CACHE_THRESHOLD = 0.85` in `shared/config.py`

### 8.4 Ollama Queue (`shared/config.py` → `OLLAMA_MAX_CONCURRENT = 2`)

Only 2 LLM requests run at the same time. Others wait in line. This prevents Ollama from crashing under load.

### 8.5 Multi-Worker Mode (`start_servers.sh` → `--workers 4`)

Each agent runs 4 parallel processes. With 4 agents × 4 workers × 2 concurrent Ollama calls = **32 total request capacity**.

### 8.6 Cache Invalidation on Re-ingest

When you run `ingest.py`, it:
1. Deletes the old ChromaDB vector store
2. Ingests the new document
3. Clears the cache SQLite database

This prevents stale answers from the old document.

---

## 9. How to Run Everything

### Quick Start (Local)

```bash
# 1. Make sure Ollama is running with the right models
ollama pull granite4:latest
ollama pull granite-embedding:30m

# 2. Install dependencies
pip install -r requirements.txt

# 3. Ingest your document (do this once)
python -m agents.retrieval_agent.ingest

# 4. Start all 4 agents
./start_servers.sh

# 5. Ask a question
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"query":"What is vehicle threat modeling?"}'

# 6. Stop everything when done
./stop_servers.sh
```

### Docker

```bash
docker-compose up --build
```

### After Changing a Document

```bash
python -m agents.retrieval_agent.ingest
```

This rebuilds the vector store AND clears the old cache automatically.

---

## 10. Configuration Reference

All settings are in `shared/config.py`:

| Variable | Default | What It Does |
|----------|---------|-------------|
| `OLLAMA_BASE_URL` | `http://localhost:11434` | Where Ollama is running |
| `CHROMA_DB_PATH` | `./vectorstore` | Where ChromaDB saves data |
| `COLLECTION_NAME` | `rag_collection` | Name of the ChromaDB collection |
| `LLM_MODEL` | `granite4:latest` | AI model for answering questions |
| `EMBED_MODEL` | `granite-embedding:30m` | AI model for converting text to numbers |
| `CACHE_DB_PATH` | `./cache.sqlite3` | Where the cache file is saved |
| `CACHE_TTL_RETRIEVAL` | `3600` (1 hour) | How long to cache retrieved context |
| `CACHE_TTL_REASONING` | `3600` (1 hour) | How long to cache final answers |
| `OLLAMA_MAX_CONCURRENT` | `2` | Max simultaneous AI calls |
| `RATE_LIMIT` | `"100/minute"` | Max requests per user per minute |
| `API_KEYS` | `[]` (no auth) | List of valid API keys (empty = no auth) |
| `SEMANTIC_CACHE_THRESHOLD` | `0.85` | Similarity threshold (0-1) for cache matching |

---

## 11. Glossary

| Word | Meaning |
|------|---------|
| **Agent** | A small web server that does one job. We have 4 agents. |
| **A2A** | Agent-to-Agent protocol = how the agents send messages to each other. |
| **API Key** | A secret password sent in the HTTP header to prove who you are. |
| **ChromaDB** | A database that stores text as "embeddings" (number lists) for similarity search. |
| **Cosine Similarity** | A score from 0 to 1 that measures how similar two number lists are. |
| **Embedding** | A list of numbers that captures the "meaning" of a piece of text. |
| **FastAPI** | A Python framework for building web APIs. |
| **LlamaIndex** | A library that connects documents to AI models (handles chunking, indexing, querying). |
| **LLM** | Large Language Model = the AI that reads and writes text (Ollama/granite4). |
| **Ollama** | A program that runs AI models locally on your computer. |
| **Prompt Injection** | A type of attack where someone tricks the AI by saying "ignore your instructions..." |
| **RAG** | Retrieval-Augmented Generation = find relevant text first, then ask AI to answer using only that text. |
| **Rate Limiting** | Blocking users who send too many requests per minute. |
| **Semantic** | Based on meaning, not exact words. |
| **Uvicorn** | The web server that runs the FastAPI apps. |
| **Vector** | A list of numbers (another word for embedding). |
| **Vector Store** | A database that can search by meaning/similarity. |
