import sqlite3
import json
import os
import logging
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger(__name__)

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "competitors.db")


def init_database():
    """Initialize SQLite database for storing competitor tracking history and changes."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS competitor_snapshots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                company_name TEXT NOT NULL,
                snapshot_data TEXT NOT NULL,
                timestamp TEXT NOT NULL,
                notes TEXT
            )
        """)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS research_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_goal TEXT NOT NULL,
                steps_count INTEGER,
                final_answer TEXT,
                created_at TEXT NOT NULL
            )
        """)
        conn.commit()
        conn.close()
        logger.info(f"Database initialized at {DB_PATH}")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")


# Initialize immediately upon module load
init_database()


def query_competitor_database(company_name: str) -> Dict[str, Any]:
    """
    Search historical database for previously collected competitor data,
    benchmarks, and previous tracked changes.
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT company_name, snapshot_data, timestamp, notes FROM competitor_snapshots WHERE LOWER(company_name) LIKE ? ORDER BY id DESC LIMIT 5",
            (f"%{company_name.lower().strip()}%",)
        )
        rows = cursor.fetchall()
        conn.close()

        if rows:
            history = []
            for row in rows:
                history.append({
                    "company_name": row[0],
                    "data": json.loads(row[1]),
                    "timestamp": row[2],
                    "notes": row[3]
                })
            return {
                "status": "found",
                "count": len(history),
                "company_name": company_name,
                "history": history,
                "latest_snapshot": history[0]
            }
        else:
            return {
                "status": "not_found",
                "message": f"No previous snapshot found for '{company_name}'. Fresh web/market research recommended.",
                "company_name": company_name
            }
    except Exception as e:
        logger.error(f"Error querying database: {e}")
        return {"status": "error", "message": str(e)}


def save_competitor_snapshot(company_name: str, data: Dict[str, Any], notes: str = "") -> bool:
    """
    Save or update a competitor snapshot in the historical database.
    """
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO competitor_snapshots (company_name, snapshot_data, timestamp, notes) VALUES (?, ?, ?, ?)",
            (company_name, json.dumps(data), datetime.now().isoformat(), notes)
        )
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        logger.error(f"Error saving competitor snapshot: {e}")
        return False


def get_all_tracked_competitors() -> List[Dict[str, Any]]:
    """Retrieve list of all unique tracked competitors from the database."""
    try:
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT company_name, MAX(timestamp) as last_updated, COUNT(*) as snapshot_count
            FROM competitor_snapshots
            GROUP BY company_name
            ORDER BY last_updated DESC
        """)
        rows = cursor.fetchall()
        conn.close()
        return [{"company_name": r[0], "last_updated": r[1], "snapshots": r[2]} for r in rows]
    except Exception as e:
        logger.error(f"Error fetching tracked competitors: {e}")
        return []


def save_research_log(user_goal: str, steps_count: int, final_answer: str) -> bool:
    """Persist a completed research session for history and auditability."""
    try:
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                "INSERT INTO research_logs (user_goal, steps_count, final_answer, created_at) VALUES (?, ?, ?, ?)",
                (user_goal, steps_count, final_answer, datetime.now().isoformat()),
            )
        return True
    except sqlite3.Error as exc:
        logger.error("Error saving research log: %s", exc)
        return False


def get_research_logs(limit: int = 20) -> List[Dict[str, Any]]:
    """Return recent research sessions for the History view."""
    try:
        with sqlite3.connect(DB_PATH) as conn:
            rows = conn.execute(
                "SELECT user_goal, steps_count, final_answer, created_at FROM research_logs ORDER BY id DESC LIMIT ?",
                (max(1, min(limit, 100)),),
            ).fetchall()
        return [{"user_goal": row[0], "steps_count": row[1], "final_answer": row[2], "created_at": row[3]} for row in rows]
    except sqlite3.Error as exc:
        logger.error("Error reading research logs: %s", exc)
        return []
