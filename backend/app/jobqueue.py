"""SQLite-backed job queue: enqueue, claim-by-update, progress, completion.

Safe across the API and worker processes: claiming happens inside a single
BEGIN IMMEDIATE transaction so only one worker can take a queued job (D2).
"""
import json
import time
from typing import Optional
from . import db


def enqueue(
    job_type: str,
    kind: str = "cpu",
    song_id: Optional[int] = None,
    payload: Optional[dict] = None,
    priority: int = 100,
    dedupe: bool = True,
) -> Optional[int]:
    """Add a job; skips insertion if an identical job is already pending."""
    conn = db.connect()
    try:
        if dedupe:
            existing = conn.execute(
                "SELECT id FROM jobs WHERE type = ? AND status IN ('queued','running') "
                "AND song_id IS ?",
                (job_type, song_id),
            ).fetchone()
            if existing:
                return None
        cur = conn.execute(
            "INSERT INTO jobs(type, kind, song_id, payload, priority) "
            "VALUES (?, ?, ?, ?, ?)",
            (job_type, kind, song_id, json.dumps(payload or {}), priority),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def claim(kind: str) -> Optional[dict]:
    """Atomically claim the next queued job of the given kind."""
    conn = db.connect()
    try:
        conn.execute("BEGIN IMMEDIATE")
        row = conn.execute(
            "SELECT * FROM jobs WHERE status = 'queued' AND kind = ? "
            "ORDER BY priority, id LIMIT 1",
            (kind,),
        ).fetchone()
        if row is None:
            conn.execute("ROLLBACK")
            return None
        now = time.time()
        conn.execute(
            "UPDATE jobs SET status='running', started_at=?, updated_at=? WHERE id=?",
            (now, now, row["id"]),
        )
        conn.commit()
        job = dict(row)
        job["status"] = "running"
        job["payload"] = json.loads(job.get("payload") or "{}")
        return job
    finally:
        conn.close()


def claim_specific(job_id: int) -> None:
    """Mark a known job running (for work executed inline in the API process)."""
    conn = db.connect()
    try:
        now = time.time()
        conn.execute(
            "UPDATE jobs SET status='running', started_at=?, updated_at=? "
            "WHERE id=? AND status='queued'",
            (now, now, job_id),
        )
        conn.commit()
    finally:
        conn.close()


def update_progress(job_id: int, progress: float, message: Optional[str] = None) -> None:
    conn = db.connect()
    try:
        conn.execute(
            "UPDATE jobs SET progress = ?, message = COALESCE(?, message), "
            "updated_at = ? WHERE id = ?",
            (min(max(progress, 0.0), 1.0), message, time.time(), job_id),
        )
        conn.commit()
    finally:
        conn.close()


def finish(job_id: int, status: str, error: Optional[str] = None,
           message: Optional[str] = None) -> None:
    conn = db.connect()
    try:
        now = time.time()
        conn.execute(
            "UPDATE jobs SET status = ?, error = ?, message = COALESCE(?, message), "
            "progress = CASE WHEN ? = 'succeeded' THEN 1.0 ELSE progress END, "
            "finished_at = ?, updated_at = ? WHERE id = ?",
            (status, error, message, status, now, now, job_id),
        )
        conn.commit()
    finally:
        conn.close()


def requeue_stuck_running() -> int:
    """Crash recovery: put jobs left 'running' by a dead worker back in queue."""
    conn = db.connect()
    try:
        cur = conn.execute(
            "UPDATE jobs SET status='queued', started_at=NULL, progress=0, "
            "updated_at=? WHERE status='running'",
            (time.time(),),
        )
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()


def list_jobs(limit: int = 200) -> list[dict]:
    conn = db.connect()
    try:
        rows = conn.execute(
            "SELECT j.*, s.title AS song_title, s.artist AS song_artist, "
            "s.rel_path AS song_rel_path "
            "FROM jobs j LEFT JOIN songs s ON s.id = j.song_id "
            "ORDER BY CASE j.status WHEN 'running' THEN 0 WHEN 'queued' THEN 1 "
            "ELSE 2 END, j.updated_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_job(job_id: int) -> Optional[dict]:
    conn = db.connect()
    try:
        row = conn.execute(
            "SELECT j.*, s.title AS song_title, s.artist AS song_artist, "
            "s.rel_path AS song_rel_path "
            "FROM jobs j LEFT JOIN songs s ON s.id = j.song_id WHERE j.id = ?",
            (job_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def jobs_updated_since(cursor: float) -> list[dict]:
    conn = db.connect()
    try:
        rows = conn.execute(
            "SELECT j.*, s.title AS song_title, s.artist AS song_artist, "
            "s.rel_path AS song_rel_path "
            "FROM jobs j LEFT JOIN songs s ON s.id = j.song_id "
            "WHERE j.updated_at > ? ORDER BY j.updated_at",
            (cursor,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()
