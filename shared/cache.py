import sqlite3
import json
import time
import threading
import hashlib
import struct
import math
import httpx
from typing import Any, Optional

from shared.config import OLLAMA_BASE_URL, EMBED_MODEL, SEMANTIC_CACHE_THRESHOLD

_local = threading.local()

def _get_conn(db_path: str) -> sqlite3.Connection:
    if not hasattr(_local, "conn") or _local.conn is None:
        _local.conn = sqlite3.connect(db_path, check_same_thread=False)
        _local.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS exact_cache (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                expires_at REAL NOT NULL
            )
            """
        )
        _local.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS semantic_cache (
                prefix TEXT,
                query_text TEXT NOT NULL,
                embedding BLOB NOT NULL,
                value TEXT NOT NULL,
                expires_at REAL NOT NULL
            )
            """
        )
        _local.conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_sem_prefix ON semantic_cache(prefix)"
        )
        _local.conn.commit()
    return _local.conn

def _make_key(*args: str) -> str:
    raw = "|".join(args)
    return hashlib.sha256(raw.encode()).hexdigest()

def _cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)

def _embedding_to_bytes(vec: list[float]) -> bytes:
    return struct.pack(f"{len(vec)}d", *vec)

def _bytes_to_embedding(data: bytes) -> list[float]:
    return list(struct.unpack(f"{len(data) // 8}d", data))

async def get_embedding(text: str) -> list[float]:
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.post(
            f"{OLLAMA_BASE_URL}/api/embed",
            json={"model": EMBED_MODEL, "input": [text]}
        )
        resp.raise_for_status()
        return resp.json()["embeddings"][0]

# --- Exact match cache (unchanged logic) ---

def exact_get(db_path: str, *args: str) -> Optional[Any]:
    conn = _get_conn(db_path)
    key = _make_key(*args)
    row = conn.execute(
        "SELECT value, expires_at FROM exact_cache WHERE key = ?", (key,)
    ).fetchone()
    if row is None:
        return None
    value, expires_at = row
    if time.time() > expires_at:
        conn.execute("DELETE FROM exact_cache WHERE key = ?", (key,))
        conn.commit()
        return None
    return json.loads(value)

def exact_set(db_path: str, ttl: int, value: Any, *args: str) -> None:
    conn = _get_conn(db_path)
    key = _make_key(*args)
    expires_at = time.time() + ttl
    conn.execute(
        "INSERT OR REPLACE INTO exact_cache (key, value, expires_at) VALUES (?, ?, ?)",
        (key, json.dumps(value), expires_at),
    )
    conn.commit()

# --- Semantic cache ---

async def semantic_get(db_path: str, prefix: str, query: str) -> Optional[Any]:
    conn = _get_conn(db_path)
    now = time.time()

    conn.execute("DELETE FROM semantic_cache WHERE expires_at < ?", (now,))
    conn.commit()

    rows = conn.execute(
        "SELECT query_text, embedding, value FROM semantic_cache WHERE prefix = ?",
        (prefix,),
    ).fetchall()

    if not rows:
        return None

    query_emb = await get_embedding(query)

    best_sim = 0.0
    best_value = None

    for query_text, emb_bytes, value_json in rows:
        stored_emb = _bytes_to_embedding(emb_bytes)
        sim = _cosine_similarity(query_emb, stored_emb)
        if sim > best_sim:
            best_sim = sim
            best_value = value_json

    if best_sim >= SEMANTIC_CACHE_THRESHOLD and best_value is not None:
        return json.loads(best_value)

    return None

async def semantic_set(db_path: str, prefix: str, query: str, value: Any, ttl: int) -> None:
    conn = _get_conn(db_path)
    embedding = await get_embedding(query)
    expires_at = time.time() + ttl
    conn.execute(
        "INSERT INTO semantic_cache (prefix, query_text, embedding, value, expires_at) "
        "VALUES (?, ?, ?, ?, ?)",
        (prefix, query, _embedding_to_bytes(embedding), json.dumps(value), expires_at),
    )
    conn.commit()

def cache_clear(db_path: str) -> None:
    conn = _get_conn(db_path)
    conn.execute("DELETE FROM exact_cache")
    conn.execute("DELETE FROM semantic_cache")
    conn.commit()
