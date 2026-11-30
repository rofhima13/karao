"""Library scan job: walk input mounts, index songs, enqueue separation.

Idempotent: unchanged files are skipped, changed files are re-indexed and
their stems marked stale, deleted files are marked missing (tasks 4.1-4.6).
"""
import logging
import os
from pathlib import Path

from . import config, dao, jobqueue, metadata, paths

log = logging.getLogger("karao.scanner")


def _content_sig(stat: os.stat_result) -> str:
    return f"{stat.st_size}:{int(stat.st_mtime)}"


def _discover() -> list[Path]:
    found = []
    if not config.INPUT_DIR.exists():
        log.warning("input dir %s does not exist", config.INPUT_DIR)
        return found
    for root, _dirs, files in os.walk(config.INPUT_DIR):
        for name in files:
            p = Path(root) / name
            if p.suffix.lower() in config.AUDIO_EXTENSIONS:
                found.append(p)
    return sorted(found)


def _index_file(path: Path, known: dict) -> dict | None:
    """Index one file if new/changed; returns the song row (or None on skip)."""
    rel = str(path.relative_to(config.INPUT_DIR))
    stat = path.stat()
    sig = _content_sig(stat)
    prev = known.get(rel)

    if prev and prev["content_sig"] == sig and prev["status"] != "missing":
        return None  # unchanged -> untouched (spec: unchanged file skipped)

    probed = metadata.probe(path)
    tags = metadata.read_tags(path)
    art = paths.artifacts(rel, path.suffix.lower())
    has_thumb = metadata.make_thumbnail(path, art["thumb"])

    fields = {
        "rel_path": rel,
        "ext": path.suffix.lower(),
        "codec": probed.get("codec"),
        "duration": probed.get("duration"),
        "title": tags["title"],
        "artist": tags["artist"],
        "album": tags["album"],
        "size": stat.st_size,
        "mtime": stat.st_mtime,
        "content_sig": sig,
        "has_thumb": int(has_thumb),
        "status": "indexed",
    }
    if metadata.looks_instrumental(path, tags):
        fields["vocal_status"] = "no_vocals"
        fields["vocal_source"] = "heuristic"
    else:
        # new or changed content: reset detection so it re-runs (spec 4.2)
        fields["vocal_status"] = "unknown"
        fields["vocal_source"] = None

    song_id = dao.upsert_song(fields)
    if prev and prev["content_sig"] != sig:
        # source changed -> stems are stale; drop records so it re-enqueues
        dao.delete_stems(song_id)
    return dao.get_song(song_id)


def _should_separate(song: dict) -> bool:
    if song["status"] == "missing":
        return False
    override = song.get("vocal_override")
    if override == "force_instrumental":
        return False
    if override != "force_vocals" and song["vocal_status"] == "no_vocals":
        return False
    return not dao.stems_current(song)


def run_scan(job: dict, progress) -> str:
    """Handler for 'scan' jobs. progress(fraction, message)."""
    progress(0.0, "walking input directories")
    files = _discover()
    known = dao.all_song_paths()
    seen = set()
    enqueued = 0

    for i, path in enumerate(files):
        rel = str(path.relative_to(config.INPUT_DIR))
        seen.add(rel)
        try:
            _index_file(path, known)
        except Exception as exc:
            log.warning("indexing failed for %s: %s", rel, exc)
            continue
        if i % 10 == 0:
            progress(0.05 + 0.85 * (i + 1) / max(len(files), 1), f"indexed {i + 1}/{len(files)}")

    # remove-detection: mark songs whose source file disappeared
    for rel, row in known.items():
        if rel not in seen and row["status"] != "missing":
            dao.update_song(row["id"], status="missing")

    progress(0.92, "enqueueing separation jobs")
    for song in dao.list_songs():
        if _should_separate(song):
            if jobqueue.enqueue("separate", kind="gpu", song_id=song["id"]) is not None:
                enqueued += 1

    return f"indexed {len(files)} files, enqueued {enqueued} separation job(s)"
