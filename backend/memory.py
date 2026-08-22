"""Small, local memory store for conversation context and durable preferences."""

import json
import os
import re
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


DB_PATH = os.path.join(os.path.dirname(__file__), "competitors.db")


def init_memory() -> None:
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """CREATE TABLE IF NOT EXISTS agent_memory (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                scope TEXT NOT NULL CHECK(scope IN ('short_term', 'long_term')),
                conversation_id TEXT NOT NULL,
                category TEXT NOT NULL,
                memory_key TEXT NOT NULL,
                value TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                UNIQUE(scope, conversation_id, memory_key)
            )"""
        )


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def remember(scope: str, conversation_id: str, memory_key: str, value: Any,
             category: str = "general") -> Dict[str, Any]:
    if scope not in {"short_term", "long_term"}:
        raise ValueError("scope must be short_term or long_term")
    timestamp = _now()
    encoded = json.dumps(value, ensure_ascii=True)
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute(
            """INSERT INTO agent_memory
               (scope, conversation_id, category, memory_key, value, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(scope, conversation_id, memory_key) DO UPDATE SET
               category=excluded.category, value=excluded.value, updated_at=excluded.updated_at""",
            (scope, conversation_id, category, memory_key, encoded, timestamp, timestamp),
        )
    return {"scope": scope, "conversation_id": conversation_id, "category": category,
            "memory_key": memory_key, "value": value, "updated_at": timestamp}


def recall(scope: Optional[str] = None, conversation_id: str = "default",
           limit: int = 20) -> List[Dict[str, Any]]:
    clauses = ["conversation_id = ?"]
    params: List[Any] = [conversation_id]
    if scope:
        clauses.append("scope = ?")
        params.append(scope)
    with sqlite3.connect(DB_PATH) as connection:
        rows = connection.execute(
            f"SELECT scope, conversation_id, category, memory_key, value, updated_at "
            f"FROM agent_memory WHERE {' AND '.join(clauses)} ORDER BY updated_at DESC LIMIT ?",
            (*params, max(1, min(limit, 100))),
        ).fetchall()
    return [{"scope": row[0], "conversation_id": row[1], "category": row[2],
             "memory_key": row[3], "value": json.loads(row[4]), "updated_at": row[5]}
            for row in rows]


def forget(conversation_id: str = "default", scope: Optional[str] = None,
           memory_key: Optional[str] = None) -> int:
    clauses = ["conversation_id = ?"]
    params: List[Any] = [conversation_id]
    if scope:
        clauses.append("scope = ?")
        params.append(scope)
    if memory_key:
        clauses.append("memory_key = ?")
        params.append(memory_key)
    with sqlite3.connect(DB_PATH) as connection:
        cursor = connection.execute(
            f"DELETE FROM agent_memory WHERE {' AND '.join(clauses)}", params
        )
        return cursor.rowcount


def context_for(question: str, conversation_id: str) -> str:
    follow_up = bool(re.match(
        r"\s*(which|what about|how about|why|how|where|when|and|those|that|it|they|them)\b",
        question,
        re.IGNORECASE,
    ))
    memories = recall("short_term", conversation_id, 8) if follow_up else []
    if not memories:
        return ""
    context = "\n".join(
        f"- {item['memory_key']}: {item['value']}" for item in reversed(memories)
    )
    return f"Previous conversation context:\n{context}"


init_memory()