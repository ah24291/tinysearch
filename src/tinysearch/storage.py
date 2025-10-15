import os
import sqlite3
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Dict, Iterable, Iterator, List, Optional, Tuple


SCHEMA = """
PRAGMA journal_mode=WAL;
PRAGMA synchronous=NORMAL;

CREATE TABLE IF NOT EXISTS docs (
  id INTEGER PRIMARY KEY,
  path TEXT NOT NULL,
  title TEXT,
  text  TEXT NOT NULL,
  length INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS terms (
  term TEXT PRIMARY KEY,
  df INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS postings (
  term TEXT NOT NULL,
  doc_id INTEGER NOT NULL,
  tf INTEGER NOT NULL,
  PRIMARY KEY (term, doc_id),
  FOREIGN KEY (doc_id) REFERENCES docs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS meta (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL
);
"""


@dataclass
class Document:
    id: Optional[int]
    path: str
    title: Optional[str]
    text: str
    length: int


class IndexStorage:
    def __init__(self, index_dir: str):
        os.makedirs(index_dir, exist_ok=True)
        self.db_path = os.path.join(index_dir, "index.sqlite")
        self._conn: Optional[sqlite3.Connection] = None

    def connect(self) -> sqlite3.Connection:
        if self._conn is None:
            self._conn = sqlite3.connect(self.db_path)
            self._conn.execute("PRAGMA foreign_keys=ON;")
        return self._conn

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Cursor]:
        conn = self.connect()
        cur = conn.cursor()
        try:
            yield cur
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            cur.close()

    def init_schema(self) -> None:
        with self.transaction() as cur:
            cur.executescript(SCHEMA)

    def reset(self) -> None:
        with self.transaction() as cur:
            cur.executescript(
                """
                DROP TABLE IF EXISTS postings;
                DROP TABLE IF EXISTS terms;
                DROP TABLE IF EXISTS docs;
                DROP TABLE IF EXISTS meta;
                """
            )
        self.init_schema()

    # Ingestion
    def insert_document(self, path: str, title: Optional[str], text: str, length: int) -> int:
        with self.transaction() as cur:
            cur.execute(
                "INSERT INTO docs(path, title, text, length) VALUES (?, ?, ?, ?)",
                (path, title, text, length),
            )
            return int(cur.lastrowid)

    def upsert_term_df(self, term: str, inc: int = 1) -> None:
        with self.transaction() as cur:
            cur.execute("SELECT df FROM terms WHERE term=?", (term,))
            row = cur.fetchone()
            if row is None:
                cur.execute("INSERT INTO terms(term, df) VALUES(?, ?)", (term, inc))
            else:
                df = int(row[0]) + inc
                cur.execute("UPDATE terms SET df=? WHERE term=?", (df, term))

    def insert_postings_bulk(self, items: Iterable[Tuple[str, int, int]]) -> None:
        with self.transaction() as cur:
            cur.executemany(
                "INSERT OR REPLACE INTO postings(term, doc_id, tf) VALUES (?, ?, ?)",
                list(items),
            )

    def set_meta(self, key: str, value: str) -> None:
        with self.transaction() as cur:
            cur.execute("INSERT OR REPLACE INTO meta(key, value) VALUES(?, ?)", (key, value))

    def get_meta(self, key: str) -> Optional[str]:
        conn = self.connect()
        cur = conn.cursor()
        try:
            cur.execute("SELECT value FROM meta WHERE key=?", (key,))
            row = cur.fetchone()
            return row[0] if row else None
        finally:
            cur.close()

    # Querying
    def stats(self) -> Tuple[int, float]:
        conn = self.connect()
        cur = conn.cursor()
        try:
            cur.execute("SELECT COUNT(*), AVG(length) FROM docs")
            total_docs, avgdl = cur.fetchone()
            return int(total_docs or 0), float(avgdl or 0.0)
        finally:
            cur.close()

    def document(self, doc_id: int) -> Document:
        conn = self.connect()
        cur = conn.cursor()
        try:
            cur.execute("SELECT id, path, title, text, length FROM docs WHERE id=?", (doc_id,))
            row = cur.fetchone()
            if row is None:
                raise KeyError(f"Document {doc_id} not found")
            return Document(id=row[0], path=row[1], title=row[2], text=row[3], length=row[4])
        finally:
            cur.close()

    def get_df(self, term: str) -> int:
        conn = self.connect()
        cur = conn.cursor()
        try:
            cur.execute("SELECT df FROM terms WHERE term=?", (term,))
            row = cur.fetchone()
            return int(row[0]) if row else 0
        finally:
            cur.close()

    def postings_for(self, term: str) -> List[Tuple[int, int]]:
        conn = self.connect()
        cur = conn.cursor()
        try:
            cur.execute("SELECT doc_id, tf FROM postings WHERE term=?", (term,))
            return [(int(r[0]), int(r[1])) for r in cur.fetchall()]
        finally:
            cur.close()
