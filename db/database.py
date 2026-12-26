from __future__ import annotations

import shutil
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator, Sequence

SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"


class Database:
    """Fine couche d'accès SQLite, thread-safe, avec transactions explicites."""

    def __init__(self, path: str | Path, schema_path: str | Path = SCHEMA_PATH) -> None:
        self.path = Path(path)
        self.schema_path = Path(schema_path)
        self._lock = threading.RLock()
        self._tx_depth = 0
        self._conn: sqlite3.Connection | None = None
        self._connect()

    def _connect(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(
            str(self.path),
            check_same_thread=False,
            isolation_level=None,
            timeout=30.0,
        )
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.execute("PRAGMA journal_mode = WAL")
        self._conn.execute("PRAGMA synchronous = NORMAL")

    @property
    def conn(self) -> sqlite3.Connection:
        if self._conn is None:
            self._connect()
        assert self._conn is not None
        return self._conn

    def initialize(self) -> None:
        with self._lock:
            self.conn.executescript(self.schema_path.read_text(encoding="utf-8"))
            columns = {row["name"] for row in self.conn.execute("PRAGMA table_info(simulation_state)")}
            if "purchase_block_set_turn" not in columns:
                self.conn.execute(
                    "ALTER TABLE simulation_state ADD COLUMN purchase_block_set_turn INTEGER NOT NULL DEFAULT 0"
                )
            call_columns = {row["name"] for row in self.conn.execute("PRAGMA table_info(agent_calls)")}
            if "call_type" not in call_columns:
                self.conn.execute(
                    "ALTER TABLE agent_calls ADD COLUMN call_type TEXT NOT NULL DEFAULT 'standard'"
                )
            for column in ("prompt_tokens", "completion_tokens", "total_tokens"):
                if column not in call_columns:
                    self.conn.execute(
                        f"ALTER TABLE agent_calls ADD COLUMN {column} INTEGER NOT NULL DEFAULT 0"
                    )
            call_columns = {row["name"] for row in self.conn.execute("PRAGMA table_info(agent_calls)")}
            for column in ("provider", "model"):
                if column not in call_columns:
                    self.conn.execute(f"ALTER TABLE agent_calls ADD COLUMN {column} TEXT")
            rag_columns = {row["name"] for row in self.conn.execute("PRAGMA table_info(rag_retrievals)")}
            if "retrieved_tokens" not in rag_columns:
                self.conn.execute(
                    "ALTER TABLE rag_retrievals ADD COLUMN retrieved_tokens INTEGER NOT NULL DEFAULT 0"
                )
            if "delivery" not in rag_columns:
                self.conn.execute(
                    "ALTER TABLE rag_retrievals ADD COLUMN delivery TEXT NOT NULL DEFAULT 'full'"
                )

    def close(self) -> None:
        with self._lock:
            if self._conn is not None:
                self._conn.close()
                self._conn = None

    def backup_to(self, path: str | Path) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp = target.with_name(target.name + ".tmp")
        with self._lock:
            dest = sqlite3.connect(str(tmp))
            try:
                self.conn.backup(dest)
            finally:
                dest.close()
        tmp.replace(target)

    def restore_from(self, path: str | Path) -> bool:
        source = Path(path)
        if not source.exists():
            return False
        with self._lock:
            src = sqlite3.connect(str(source))
            try:
                if self._conn is None:
                    self._connect()
                src.backup(self.conn)
            finally:
                src.close()
            self._tx_depth = 0
            self.initialize()
        return True

    def reset(self) -> None:
        with self._lock:
            self.close()
            for suffix in ("", "-wal", "-shm", "-journal"):
                candidate = Path(str(self.path) + suffix)
                if candidate.exists():
                    candidate.unlink()
            self._tx_depth = 0
            self._connect()
            self.initialize()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        with self._lock:
            outer = self._tx_depth == 0
            if outer:
                self.conn.execute("BEGIN IMMEDIATE")
            self._tx_depth += 1
            try:
                yield self.conn
            except Exception:
                self._tx_depth -= 1
                if outer:
                    self.conn.execute("ROLLBACK")
                raise
            else:
                self._tx_depth -= 1
                if outer:
                    self.conn.execute("COMMIT")

    def execute(self, sql: str, params: Sequence[Any] | dict[str, Any] = ()) -> int:
        with self._lock:
            cur = self.conn.execute(sql, params)
            return int(cur.lastrowid or 0)

    def executemany(self, sql: str, seq: Sequence[Sequence[Any]]) -> None:
        with self._lock:
            self.conn.executemany(sql, seq)

    def query(self, sql: str, params: Sequence[Any] | dict[str, Any] = ()) -> list[dict[str, Any]]:
        with self._lock:
            cur = self.conn.execute(sql, params)
            return [dict(row) for row in cur.fetchall()]

    def query_one(
        self, sql: str, params: Sequence[Any] | dict[str, Any] = ()
    ) -> dict[str, Any] | None:
        with self._lock:
            cur = self.conn.execute(sql, params)
            row = cur.fetchone()
            return dict(row) if row is not None else None

    def scalar(self, sql: str, params: Sequence[Any] | dict[str, Any] = (), default: Any = None) -> Any:
        with self._lock:
            cur = self.conn.execute(sql, params)
            row = cur.fetchone()
            return row[0] if row is not None and row[0] is not None else default
