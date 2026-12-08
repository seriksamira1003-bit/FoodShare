"""SQLite қосылымы, транзакциялар және метадеректер."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path

from .migrations import initialize_database


class ConnectionMixin:
    def __init__(self, path: str | Path):
        self.path = str(path)
        self.migration_backup: str | None = None
        if self.path != ":memory:":
            Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.connection = sqlite3.connect(self.path, timeout=10, isolation_level=None)
        self.connection.row_factory = sqlite3.Row
        self.connection.execute("PRAGMA foreign_keys=ON")
        self.connection.execute("PRAGMA journal_mode=WAL")
        self.connection.execute("PRAGMA busy_timeout=10000")
        try:
            self.initialize()
        except Exception:
            self.connection.close()
            raise

    @contextmanager
    def transaction(self):
        self.connection.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

    def initialize(self):
        initialize_database(self)

    def get_meta(self, key: str) -> str | None:
        row = self.connection.execute("SELECT value FROM app_meta WHERE key=?", (key,)).fetchone()
        return row["value"] if row else None

    def set_meta(self, key: str, value: str):
        self.connection.execute(
            "INSERT INTO app_meta(key,value) VALUES (?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))

    def close(self):
        self.connection.close()
