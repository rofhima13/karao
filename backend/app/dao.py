"""Data-access layer for songs, stems, lyrics, midi, and settings."""
import time
from typing import Any, Optional
from . import config, db


def _now() -> float:
    return time.time()


# ---------------------------------------------------------------- settings

def get_settings(conn=None) -> dict[str, str]:
    own = conn is None
    conn = conn or db.connect()
    try:
        rows = conn.execute("SELECT key, value FROM settings").fetchall()
        merged = dict(config.DEFAULT_SETTINGS)
        merged.update({r["key"]: r["value"] for r in rows})
        return merged
    finally:
        if own:
            conn.close()


def get_setting(key: str) -> str:
    return get_settings().get(key, config.DEFAULT_SETTINGS.get(key, ""))


def set_settings(values: dict[str, str]) -> None:
    conn = db.connect()
    try:
        for key, value in values.items():
            conn.execute(
                "INSERT INTO settings(key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, str(value)),
            )
        conn.commit()
    finally:
        conn.close()


# ------------------------------------------------------------------- songs

def upsert_song(fields: dict[str, Any]) -> int:
    """Insert or update a song by rel_path; returns the song id."""
    conn = db.connect()
    try:
        existing = conn.execute(
            "SELECT id FROM songs WHERE rel_path = ?", (fields["rel_path"],)
        ).fetchone()
        fields = dict(fields, updated_at=_now())
        if existing:
            sets = ", ".join(f"{k} = ?" for k in fields)
            conn.execute(
                f"UPDATE songs SET {sets} WHERE id = ?",
                (*fields.values(), existing["id"]),
            )
            conn.commit()
            return existing["id"]
        cols = ", ".join(fields)
        marks = ", ".join("?" for _ in fields)
        cur = conn.execute(
            f"INSERT INTO songs({cols}) VALUES ({marks})", tuple(fields.values())
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def update_song(song_id: int, **fields) -> None:
    conn = db.connect()
    try:
        fields["updated_at"] = _now()
        sets = ", ".join(f"{k} = ?" for k in fields)
        conn.execute(f"UPDATE songs SET {sets} WHERE id = ?", (*fields.values(), song_id))
        conn.commit()
    finally:
        conn.close()


def get_song(song_id: int) -> Optional[dict]:
    conn = db.connect()
    try:
        row = conn.execute("SELECT * FROM songs WHERE id = ?", (song_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_song_by_rel_path(rel_path: str) -> Optional[dict]:
    conn = db.connect()
    try:
        row = conn.execute(
            "SELECT * FROM songs WHERE rel_path = ?", (rel_path,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def list_songs(status_not: str = "missing") -> list[dict]:
    conn = db.connect()
    try:
        rows = conn.execute(
            "SELECT * FROM songs WHERE status != ? ORDER BY rel_path", (status_not,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


_SORT_ORDERS = {
    "title": "title COLLATE NOCASE, artist COLLATE NOCASE",
    "artist": "artist COLLATE NOCASE, album COLLATE NOCASE, title COLLATE NOCASE",
    "album": "album COLLATE NOCASE, title COLLATE NOCASE",
    "duration": "duration",
    "recent": "created_at DESC",
}


def search_songs(search: str = "", sort: str = "title", album: str = "",
                 artist: str = "", status_not: str = "missing") -> list[dict]:
    """Flat, searchable/sortable track listing over the songs table.

    `search` matches title/artist/album case-insensitively; `album`/`artist`
    apply exact (case-insensitive) filters for drilling into a group.
    """
    order = _SORT_ORDERS.get(sort, _SORT_ORDERS["title"])
    where = ["status != ?"]
    params: list[Any] = [status_not]
    if search:
        like = f"%{search}%"
        where.append("(title LIKE ? OR artist LIKE ? OR album LIKE ?)")
        params += [like, like, like]
    if album:
        where.append("album = ? COLLATE NOCASE")
        params.append(album)
    if artist:
        where.append("artist = ? COLLATE NOCASE")
        params.append(artist)
    conn = db.connect()
    try:
        rows = conn.execute(
            f"SELECT * FROM songs WHERE {' AND '.join(where)} ORDER BY {order}",
            params,
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def list_albums(search: str = "") -> list[dict]:
    """Albums grouped from song metadata with counts and a thumb-bearing song."""
    where = ["status != 'missing'", "album IS NOT NULL", "album != ''"]
    params: list[Any] = []
    if search:
        like = f"%{search}%"
        where.append("(album LIKE ? OR artist LIKE ? OR title LIKE ?)")
        params += [like, like, like]
    conn = db.connect()
    try:
        rows = conn.execute(
            f"""SELECT album,
                       COUNT(*) AS count,
                       COUNT(DISTINCT artist) AS artist_count,
                       MIN(artist) AS artist,
                       MAX(CASE WHEN has_thumb THEN id END) AS thumb_song_id
                FROM songs WHERE {' AND '.join(where)}
                GROUP BY album COLLATE NOCASE
                ORDER BY album COLLATE NOCASE""",
            params,
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def list_artists(search: str = "") -> list[dict]:
    """Artists grouped from song metadata with counts and a thumb-bearing song."""
    where = ["status != 'missing'", "artist IS NOT NULL", "artist != ''"]
    params: list[Any] = []
    if search:
        like = f"%{search}%"
        where.append("artist LIKE ?")
        params.append(like)
    conn = db.connect()
    try:
        rows = conn.execute(
            f"""SELECT artist,
                       COUNT(*) AS count,
                       COUNT(DISTINCT album) AS album_count,
                       MAX(CASE WHEN has_thumb THEN id END) AS thumb_song_id
                FROM songs WHERE {' AND '.join(where)}
                GROUP BY artist COLLATE NOCASE
                ORDER BY artist COLLATE NOCASE""",
            params,
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def song_count(status_not: str = "missing") -> int:
    """Number of indexed songs (excludes `missing`), for empty-library checks."""
    conn = db.connect()
    try:
        row = conn.execute(
            "SELECT COUNT(*) AS n FROM songs WHERE status != ?", (status_not,)
        ).fetchone()
        return row["n"] or 0
    finally:
        conn.close()


def all_song_paths() -> dict[str, dict]:
    """rel_path -> {id, content_sig, status} for every known song."""
    conn = db.connect()
    try:
        rows = conn.execute(
            "SELECT id, rel_path, content_sig, status FROM songs"
        ).fetchall()
        return {r["rel_path"]: dict(r) for r in rows}
    finally:
        conn.close()


# ------------------------------------------------------------------- stems

def record_stem(song_id: int, kind: str, rel_path: str, source_sig: str) -> None:
    conn = db.connect()
    try:
        conn.execute(
            "INSERT INTO stems(song_id, kind, rel_path, source_sig) VALUES (?, ?, ?, ?) "
            "ON CONFLICT(song_id, kind) DO UPDATE SET "
            "rel_path=excluded.rel_path, source_sig=excluded.source_sig, "
            "created_at=strftime('%s','now')",
            (song_id, kind, rel_path, source_sig),
        )
        conn.commit()
    finally:
        conn.close()


def get_stems(song_id: int) -> dict[str, dict]:
    conn = db.connect()
    try:
        rows = conn.execute("SELECT * FROM stems WHERE song_id = ?", (song_id,)).fetchall()
        return {r["kind"]: dict(r) for r in rows}
    finally:
        conn.close()


def delete_stems(song_id: int) -> None:
    conn = db.connect()
    try:
        conn.execute("DELETE FROM stems WHERE song_id = ?", (song_id,))
        conn.commit()
    finally:
        conn.close()


def stems_current(song: dict) -> bool:
    """True when both stems exist and match the song's current content_sig."""
    stems = get_stems(song["id"])
    return all(
        kind in stems and stems[kind]["source_sig"] == song["content_sig"]
        for kind in ("instrumental", "acapella")
    )


# ------------------------------------------------------------------ lyrics

def upsert_lyrics(song_id: int, **fields) -> None:
    conn = db.connect()
    try:
        conn.execute(
            "INSERT INTO lyrics(song_id) VALUES (?) ON CONFLICT(song_id) DO NOTHING",
            (song_id,),
        )
        fields["updated_at"] = _now()
        sets = ", ".join(f"{k} = ?" for k in fields)
        conn.execute(
            f"UPDATE lyrics SET {sets} WHERE song_id = ?", (*fields.values(), song_id)
        )
        conn.commit()
    finally:
        conn.close()


def get_lyrics(song_id: int) -> Optional[dict]:
    conn = db.connect()
    try:
        row = conn.execute("SELECT * FROM lyrics WHERE song_id = ?", (song_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


# -------------------------------------------------------------------- midi

def upsert_midi(song_id: int, rel_path: str, **fields) -> None:
    conn = db.connect()
    try:
        conn.execute(
            "INSERT INTO midi(song_id, rel_path) VALUES (?, ?) "
            "ON CONFLICT(song_id) DO UPDATE SET rel_path=excluded.rel_path",
            (song_id, rel_path),
        )
        if fields:
            fields["updated_at"] = _now()
            sets = ", ".join(f"{k} = ?" for k in fields)
            conn.execute(
                f"UPDATE midi SET {sets} WHERE song_id = ?", (*fields.values(), song_id)
            )
        conn.commit()
    finally:
        conn.close()


def update_midi(song_id: int, **fields) -> None:
    conn = db.connect()
    try:
        fields["updated_at"] = _now()
        sets = ", ".join(f"{k} = ?" for k in fields)
        conn.execute(
            f"UPDATE midi SET {sets} WHERE song_id = ?", (*fields.values(), song_id)
        )
        conn.commit()
    finally:
        conn.close()


def get_midi(song_id: int) -> Optional[dict]:
    conn = db.connect()
    try:
        row = conn.execute("SELECT * FROM midi WHERE song_id = ?", (song_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()
