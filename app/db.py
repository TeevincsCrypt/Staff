"""SQLite on the Sprite's persistent disk. All job state survives sleeps and restarts."""
import json
import secrets
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY, request TEXT NOT NULL, title TEXT, state TEXT NOT NULL, mode TEXT NOT NULL,
  source TEXT NOT NULL, dedupe_key TEXT UNIQUE, error TEXT, result TEXT,
  created_at TEXT NOT NULL, started_at TEXT, finished_at TEXT, guest TEXT);
CREATE TABLE IF NOT EXISTS tasks (
  id TEXT PRIMARY KEY, job_id TEXT NOT NULL, step TEXT NOT NULL, worker TEXT NOT NULL, kind TEXT NOT NULL,
  objective TEXT NOT NULL, state TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0, result TEXT, error TEXT,
  runner TEXT, created_at TEXT NOT NULL, started_at TEXT, finished_at TEXT);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT, job_id TEXT, agent TEXT, kind TEXT NOT NULL, message TEXT NOT NULL,
  data TEXT, at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS approvals (
  id TEXT PRIMARY KEY, job_id TEXT NOT NULL, summary TEXT NOT NULL, status TEXT NOT NULL,
  created_at TEXT NOT NULL, expires_at TEXT NOT NULL, decided_at TEXT, decided_via TEXT, reason TEXT);
CREATE TABLE IF NOT EXISTS actions (
  id TEXT PRIMARY KEY, approval_id TEXT NOT NULL, job_id TEXT NOT NULL, connector TEXT NOT NULL,
  operation TEXT NOT NULL, target TEXT NOT NULL, summary TEXT NOT NULL, payload TEXT NOT NULL,
  payload_sha TEXT NOT NULL, status TEXT NOT NULL, attempts INTEGER NOT NULL DEFAULT 0,
  result TEXT, error TEXT, executed_at TEXT);
CREATE TABLE IF NOT EXISTS deliverables (
  id TEXT PRIMARY KEY, job_id TEXT NOT NULL, kind TEXT NOT NULL, title TEXT NOT NULL, filename TEXT NOT NULL,
  mime TEXT NOT NULL, summary TEXT, content TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS worker_tasks (
  key TEXT PRIMARY KEY, state TEXT NOT NULL, result TEXT, error TEXT, retryable INTEGER,
  started_at TEXT, finished_at TEXT);
CREATE TABLE IF NOT EXISTS kv (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS events_job ON events(job_id);
CREATE INDEX IF NOT EXISTS tasks_job ON tasks(job_id);
"""
JSON_COLUMNS = {"result", "data", "payload", "runner", "value"}


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id(prefix: str) -> str:
    return f"{prefix}_{secrets.token_hex(5)}"


class Database:
    def __init__(self, path=None):
        self.conn = sqlite3.connect(path or config.state_dir() / "staff.db", check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.lock = threading.RLock()
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.executescript(SCHEMA)
        if "guest" not in {c["name"] for c in self.conn.execute("PRAGMA table_info(jobs)")}:
            self.conn.execute("ALTER TABLE jobs ADD COLUMN guest TEXT")  # Databases made before visitors could start jobs.

    @contextmanager
    def tx(self):
        with self.lock, self.conn:
            yield self.conn

    @staticmethod
    def _row(row):
        if row is None:
            return None
        item = dict(row)
        for key in JSON_COLUMNS & item.keys():
            if item[key] is not None:
                item[key] = json.loads(item[key])
        return item

    @staticmethod
    def _encode(values: dict) -> dict:
        return {k: json.dumps(v) if k in JSON_COLUMNS and v is not None else v for k, v in values.items()}

    def all(self, sql: str, *args) -> list[dict]:
        with self.lock:
            return [self._row(r) for r in self.conn.execute(sql, args).fetchall()]

    def one(self, sql: str, *args) -> dict | None:
        with self.lock:
            return self._row(self.conn.execute(sql, args).fetchone())

    def insert(self, table: str, **values) -> None:
        values = self._encode(values)
        names = ", ".join(values)
        with self.tx() as c:
            c.execute(f"INSERT INTO {table} ({names}) VALUES ({', '.join('?' * len(values))})", list(values.values()))

    def update(self, table: str, key: str, where: str = "1", args: tuple = (), **values) -> bool:
        """Update one row; returns whether it matched, so callers can claim work atomically."""
        values = self._encode(values)
        sets = ", ".join(f"{k} = ?" for k in values)
        id_column = "key" if table in ("worker_tasks", "kv") else "id"
        with self.tx() as c:
            cursor = c.execute(f"UPDATE {table} SET {sets} WHERE {id_column} = ? AND {where}",
                               [*values.values(), key, *args])
            return cursor.rowcount == 1

    def event(self, kind: str, message: str, job_id: str | None = None, agent: str = "coordinator", data=None):
        self.insert("events", job_id=job_id, agent=agent, kind=kind, message=message, data=data, at=now())

    def get_kv(self, key: str, default=None):
        row = self.one("SELECT value FROM kv WHERE key = ?", key)
        return row["value"] if row else default

    def set_kv(self, key: str, value) -> None:
        with self.tx() as c:
            c.execute("INSERT INTO kv VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                      (key, json.dumps(value)))
