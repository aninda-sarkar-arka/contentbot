import json
import sqlite3
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
from typing import Generator

import app.config as config

SCHEMA_VERSION = 2


def _connect() -> sqlite3.Connection:
    db_path = config.DB_PATH
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


@contextmanager
def get_db() -> Generator[sqlite3.Connection, None, None]:
    conn = _connect()
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    sql = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")
    conn = _connect()
    try:
        conn.executescript(sql)
        version = conn.execute("PRAGMA user_version").fetchone()[0]
        if version < 2:
            try:
                conn.execute(
                    "ALTER TABLE videos ADD COLUMN guess_date INTEGER NOT NULL DEFAULT 0"
                )
            except sqlite3.OperationalError:
                pass
            conn.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        conn.commit()
    finally:
        conn.close()


# ----- Videos -----

def add_video(
    id: str,
    original_file_name: str,
    title: str,
    date: str,
    guess_date: bool,
    speakers: list[str],
    fingerprint: str,
    added_at: float | None = None,
) -> None:
    if added_at is None:
        added_at = time.time()
    with get_db() as conn:
        conn.execute(
            """INSERT INTO videos
               (id, original_file_name, title, date, guess_date, speakers, fingerprint, added_at)
               VALUES (?,?,?,?,?,?,?,?)""",
            (id, original_file_name, title, date, int(guess_date),
             json.dumps(speakers), fingerprint, added_at),
        )


def list_videos() -> list[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute(
            """SELECT v.*, COUNT(c.id) AS cue_count
               FROM videos v
               LEFT JOIN cues c ON c.video_id = v.id
               GROUP BY v.id
               ORDER BY v.added_at DESC"""
        ).fetchall()


def get_video(id: str) -> sqlite3.Row | None:
    with get_db() as conn:
        return conn.execute("SELECT * FROM videos WHERE id=?", (id,)).fetchone()


def update_video_title(id: str, title: str) -> None:
    with get_db() as conn:
        conn.execute("UPDATE videos SET title=? WHERE id=?", (title.strip(), id))


def delete_video(id: str) -> None:
    with get_db() as conn:
        conn.execute("DELETE FROM videos WHERE id=?", (id,))


def find_video_by_fingerprint(fp: str) -> sqlite3.Row | None:
    if not fp:
        return None
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM videos WHERE fingerprint=?", (fp,)
        ).fetchone()


# ----- Cues -----

def add_cues(video_id: str, cues: list) -> None:
    with get_db() as conn:
        conn.executemany(
            """INSERT INTO cues (video_id, idx, start_ms, end_ms, speaker, text)
               VALUES (?,?,?,?,?,?)""",
            [(video_id, c.idx, c.start_ms, c.end_ms, c.speaker, c.text) for c in cues],
        )


def get_cues(video_id: str) -> list[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM cues WHERE video_id=? ORDER BY idx", (video_id,)
        ).fetchall()


def get_context_cues(video_id: str, idx: int, before: int = 2, after: int = 2) -> list[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM cues WHERE video_id=? AND idx BETWEEN ? AND ? ORDER BY idx",
            (video_id, idx - before, idx + after),
        ).fetchall()


# ----- Search -----

def search_cues(query: str, limit: int = 200) -> list[dict]:
    from app.search.fts import build_fts_query, extract_query_words, exact_rank

    fts_q = build_fts_query(query)
    if not fts_q:
        return []

    words = extract_query_words(query)

    with get_db() as conn:
        rows = conn.execute(
            """SELECT c.id, c.video_id, c.idx, c.start_ms, c.end_ms, c.speaker, c.text,
                      v.title AS video_title, v.date AS video_date, v.guess_date,
                      cues_fts.rank AS fts_rank
               FROM cues_fts
               JOIN cues c ON cues_fts.rowid = c.id
               JOIN videos v ON c.video_id = v.id
               WHERE cues_fts MATCH ?
               ORDER BY cues_fts.rank
               LIMIT ?""",
            (fts_q, limit * 2),
        ).fetchall()

    results = [dict(r) for r in rows]

    results.sort(key=lambda r: (exact_rank(r["text"], words), r.get("fts_rank", 0)))

    return results[:limit]


# ----- History -----

def upsert_history(kind: str, query: str, answer: str = "", result_count: int = 0) -> None:
    with get_db() as conn:
        existing = conn.execute(
            "SELECT id FROM history WHERE kind=? AND LOWER(query)=LOWER(?)",
            (kind, query),
        ).fetchone()
        if existing:
            conn.execute(
                "UPDATE history SET answer=?, created_at=? WHERE id=?",
                (answer, time.time(), existing["id"]),
            )
        else:
            conn.execute(
                "INSERT INTO history (id, kind, query, answer, created_at) VALUES (?,?,?,?,?)",
                (str(uuid.uuid4()), kind, query, answer, time.time()),
            )
        to_delete = conn.execute(
            "SELECT id FROM history WHERE kind=? ORDER BY created_at DESC LIMIT -1 OFFSET 10",
            (kind,),
        ).fetchall()
        for row in to_delete:
            conn.execute("DELETE FROM history WHERE id=?", (row["id"],))


def list_history(kind: str = "search", limit: int = 10) -> list[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM history WHERE kind=? ORDER BY created_at DESC LIMIT ?",
            (kind, limit),
        ).fetchall()


def delete_history_item(id: str) -> None:
    with get_db() as conn:
        conn.execute("DELETE FROM history WHERE id=?", (id,))


# ----- Upload log -----

def log_upload(file_name: str, result: str) -> None:
    with get_db() as conn:
        conn.execute(
            "INSERT INTO upload_log (file_name, result, created_at) VALUES (?,?,?)",
            (file_name, result, time.time()),
        )


def update_video_summary(id: str, summary: str) -> None:
    with get_db() as conn:
        conn.execute("UPDATE videos SET summary=? WHERE id=?", (summary.strip(), id))


# ----- Names (misheard corrections) -----

def list_names() -> list[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute("SELECT * FROM names ORDER BY heard").fetchall()


# ----- Topics -----

def ensure_topic(name: str) -> int:
    with get_db() as conn:
        conn.execute("INSERT OR IGNORE INTO topics (name) VALUES (?)", (name,))
        return conn.execute("SELECT id FROM topics WHERE name=?", (name,)).fetchone()["id"]


def add_cue_topic(cue_id: int, topic_id: int) -> None:
    with get_db() as conn:
        conn.execute(
            "INSERT OR IGNORE INTO cue_topics (cue_id, topic_id) VALUES (?,?)",
            (cue_id, topic_id),
        )


def clear_video_topics(video_id: str) -> None:
    with get_db() as conn:
        conn.execute(
            "DELETE FROM cue_topics WHERE cue_id IN (SELECT id FROM cues WHERE video_id=?)",
            (video_id,),
        )


def get_topics() -> list[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute(
            """SELECT t.id, t.name, t.brief,
                      COUNT(DISTINCT ct.cue_id) AS cue_count,
                      COUNT(DISTINCT c.video_id) AS video_count
               FROM topics t
               LEFT JOIN cue_topics ct ON ct.topic_id = t.id
               LEFT JOIN cues c ON c.id = ct.cue_id
               GROUP BY t.id
               ORDER BY cue_count DESC"""
        ).fetchall()


def get_topic_cues(topic_id: int, limit: int = 50) -> list[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute(
            """SELECT c.id, c.idx, c.start_ms, c.speaker, c.text,
                      v.id AS video_id, v.title AS video_title, v.date AS video_date
               FROM cue_topics ct
               JOIN cues c ON c.id = ct.cue_id
               JOIN videos v ON v.id = c.video_id
               WHERE ct.topic_id = ?
               ORDER BY v.date DESC, c.idx
               LIMIT ?""",
            (topic_id, limit),
        ).fetchall()


# ----- Q&A -----

def add_qa(video_id: str, question_cue_ids: list[int], answer_cue_ids: list[int]) -> None:
    with get_db() as conn:
        conn.execute(
            "INSERT INTO qa (video_id, question_cue_ids, answer_cue_ids) VALUES (?,?,?)",
            (video_id, json.dumps(question_cue_ids), json.dumps(answer_cue_ids)),
        )


def clear_video_qa(video_id: str) -> None:
    with get_db() as conn:
        conn.execute("DELETE FROM qa WHERE video_id=?", (video_id,))


# ----- Upload log -----

def list_upload_log(limit: int = 50) -> list[sqlite3.Row]:
    with get_db() as conn:
        return conn.execute(
            "SELECT * FROM upload_log ORDER BY created_at DESC LIMIT ?", (limit,)
        ).fetchall()
