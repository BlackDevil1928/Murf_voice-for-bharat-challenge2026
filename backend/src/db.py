import json
import logging
import os
import sqlite3
from typing import Any, Optional

logger = logging.getLogger("db")

# Store DB in the backend folder
DB_PATH = os.path.join(os.path.dirname(__file__), "..", "users.db")


def init_db():
    logger.info(f"Initializing database at {DB_PATH}")
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id TEXT PRIMARY KEY,
                name TEXT,
                language_preference TEXT,
                facts TEXT,
                last_interaction TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        conn.commit()


def save_user(user_id: str, name: str, language_preference: str, facts: dict[str, Any]):
    logger.info(f"Saving user {user_id}: {name}")
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute(
            """
            INSERT INTO users (user_id, name, language_preference, facts, last_interaction)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id) DO UPDATE SET
                name=excluded.name,
                language_preference=excluded.language_preference,
                facts=excluded.facts,
                last_interaction=CURRENT_TIMESTAMP
        """,
            (user_id, name, language_preference, json.dumps(facts)),
        )
        conn.commit()


def get_user(user_id: str) -> Optional[dict[str, Any]]:
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        cur = conn.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
        row = cur.fetchone()
        if row:
            return {
                "user_id": row["user_id"],
                "name": row["name"],
                "language_preference": row["language_preference"],
                "facts": json.loads(row["facts"]),
                "last_interaction": row["last_interaction"],
            }
        return None
