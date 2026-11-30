"""SQLite bootstrap: WAL mode, schema creation on first boot, connections."""
import sqlite3
from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS songs (
    id INTEGER PRIMARY KEY,
    rel_path TEXT NOT NULL UNIQUE,          -- path relative to the input root
    ext TEXT NOT NULL,                      -- source extension, e.g. ".mp3"
    codec TEXT,                             -- probed audio codec
    title TEXT,
    artist TEXT,
    album TEXT,
    duration REAL,
    size INTEGER,
    mtime REAL,
    content_sig TEXT,                       -- size:mtime signature for change detection
    has_thumb INTEGER NOT NULL DEFAULT 0,
    vocal_status TEXT NOT NULL DEFAULT 'unknown',  -- unknown | vocals | no_vocals
    vocal_source TEXT,                      -- heuristic | energy | override
    vocal_ratio REAL,                       -- measured RMS ratio, when computed
    vocal_override TEXT,                    -- NULL | force_vocals | force_instrumental
    status TEXT NOT NULL DEFAULT 'indexed', -- indexed | processed | missing
    created_at REAL NOT NULL DEFAULT (strftime('%s','now')),
    updated_at REAL NOT NULL DEFAULT (strftime('%s','now'))
);
CREATE INDEX IF NOT EXISTS idx_songs_status ON songs(status);
CREATE INDEX IF NOT EXISTS idx_songs_artist ON songs(artist);
CREATE INDEX IF NOT EXISTS idx_songs_album ON songs(album);

CREATE TABLE IF NOT EXISTS stems (
    id INTEGER PRIMARY KEY,
    song_id INTEGER NOT NULL REFERENCES songs(id) ON DELETE CASCADE,
    kind TEXT NOT NULL,                     -- instrumental | acapella
    rel_path TEXT NOT NULL,                 -- path relative to the output root
    source_sig TEXT,                        -- songs.content_sig at generation time
    created_at REAL NOT NULL DEFAULT (strftime('%s','now')),
    UNIQUE(song_id, kind)
);

CREATE TABLE IF NOT EXISTS lyrics (
    song_id INTEGER PRIMARY KEY REFERENCES songs(id) ON DELETE CASCADE,
    source TEXT,                            -- local_lrc | lrclib | whisper
    status TEXT NOT NULL DEFAULT 'pending', -- pending | ready | failed
    word_timed INTEGER NOT NULL DEFAULT 0,
    rel_path TEXT,                          -- LRC path relative to the output root
    error TEXT,
    updated_at REAL NOT NULL DEFAULT (strftime('%s','now'))
);

CREATE TABLE IF NOT EXISTS midi (
    song_id INTEGER PRIMARY KEY REFERENCES songs(id) ON DELETE CASCADE,
    rel_path TEXT NOT NULL,                 -- uploaded .mid, relative to output root
    musicxml_rel_path TEXT,
    tempo_map_rel_path TEXT,
    sync_offset REAL NOT NULL DEFAULT 0,    -- seconds added to audio time for score sync
    error TEXT,
    updated_at REAL NOT NULL DEFAULT (strftime('%s','now'))
);

CREATE TABLE IF NOT EXISTS jobs (
    id INTEGER PRIMARY KEY,
    type TEXT NOT NULL,                     -- scan | separate | lyrics | transcode
    kind TEXT NOT NULL DEFAULT 'cpu',       -- gpu | cpu
    song_id INTEGER REFERENCES songs(id) ON DELETE SET NULL,
    status TEXT NOT NULL DEFAULT 'queued',  -- queued | running | succeeded | failed
    progress REAL NOT NULL DEFAULT 0,
    message TEXT,
    error TEXT,
    payload TEXT,                           -- JSON
    priority INTEGER NOT NULL DEFAULT 100,
    created_at REAL NOT NULL DEFAULT (strftime('%s','now')),
    started_at REAL,
    finished_at REAL,
    updated_at REAL NOT NULL DEFAULT (strftime('%s','now'))
);
CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status, kind, priority, id);
CREATE INDEX IF NOT EXISTS idx_jobs_updated ON jobs(updated_at);

CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
"""


def connect() -> sqlite3.Connection:
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(config.DB_PATH, timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA synchronous=NORMAL")
    conn.execute("PRAGMA foreign_keys=ON")
    conn.execute("PRAGMA busy_timeout=30000")
    return conn


def init_db() -> None:
    """Create the schema and seed default settings on first boot."""
    conn = connect()
    try:
        conn.executescript(SCHEMA)
        for key, value in config.DEFAULT_SETTINGS.items():
            conn.execute(
                "INSERT OR IGNORE INTO settings(key, value) VALUES (?, ?)",
                (key, value),
            )
        conn.commit()
    finally:
        conn.close()
