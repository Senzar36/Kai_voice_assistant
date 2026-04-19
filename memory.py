"""
KAI Memory
Stores short-term conversation context and long-term preferences using SQLite.
"""

import sqlite3
import json
import os
from datetime import datetime
import config

DB_PATH = os.path.join(config.KAI_WORKSPACE, "kai_memory.db")

class Memory:
    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self._init_db()

    def _init_db(self):
        c = self.conn.cursor()
        # Long-term preferences
        c.execute("""
            CREATE TABLE IF NOT EXISTS preferences (
                key TEXT PRIMARY KEY,
                value TEXT,
                updated_at TEXT
            )
        """)
        # Conversation history
        c.execute("""
            CREATE TABLE IF NOT EXISTS conversations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                role TEXT,
                content TEXT,
                timestamp TEXT
            )
        """)
        # Facts Kai has learned about you
        c.execute("""
            CREATE TABLE IF NOT EXISTS facts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                fact TEXT,
                created_at TEXT
            )
        """)
        self.conn.commit()

    def save_preference(self, key: str, value: str):
        """Save a user preference."""
        c = self.conn.cursor()
        c.execute(
            "INSERT OR REPLACE INTO preferences (key, value, updated_at) VALUES (?, ?, ?)",
            (key, value, datetime.now().isoformat())
        )
        self.conn.commit()

    def get_preference(self, key: str, default=None):
        """Get a user preference."""
        c = self.conn.cursor()
        c.execute("SELECT value FROM preferences WHERE key = ?", (key,))
        row = c.fetchone()
        return row[0] if row else default

    def add_to_history(self, role: str, content: str):
        """Add a message to conversation history."""
        c = self.conn.cursor()
        c.execute(
            "INSERT INTO conversations (role, content, timestamp) VALUES (?, ?, ?)",
            (role, content, datetime.now().isoformat())
        )
        self.conn.commit()

    def get_recent_history(self, limit: int = 20) -> list:
        """Get the most recent conversation turns."""
        c = self.conn.cursor()
        c.execute(
            "SELECT role, content FROM conversations ORDER BY id DESC LIMIT ?",
            (limit,)
        )
        rows = c.fetchall()
        return [{"role": r[0], "content": r[1]} for r in reversed(rows)]

    def learn_fact(self, fact: str):
        """Store a fact Kai has learned about the user."""
        c = self.conn.cursor()
        c.execute(
            "INSERT INTO facts (fact, created_at) VALUES (?, ?)",
            (fact, datetime.now().isoformat())
        )
        self.conn.commit()

    def get_facts(self) -> list:
        """Get all learned facts."""
        c = self.conn.cursor()
        c.execute("SELECT fact FROM facts ORDER BY id")
        return [row[0] for row in c.fetchall()]

    def close(self):
        self.conn.close()
