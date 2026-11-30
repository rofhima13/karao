"""Quality-tier streaming transcodes (D7, group 6).

Tiers below "original" are transcoded once into a cache under the output
mount and range-served from there; stored stems/sources are never modified.
"""
import logging
import subprocess
import threading
import time
from pathlib import Path

from . import config, jobqueue

log = logging.getLogger("karao.transcode")

# tier -> (bitrate, ffmpeg codec); delivered as AAC in .m4a for compatibility
TIERS = {
    "high": "256k",
    "medium": "128k",
    "low": "64k",
}

MEDIA_TYPES = {
    ".mp3": "audio/mpeg",
    ".flac": "audio/flac",
    ".m4a": "audio/mp4",
    ".aac": "audio/aac",
    ".ogg": "audio/ogg",
    ".opus": "audio/ogg",
    ".wav": "audio/wav",
    ".wma": "audio/x-ms-wma",
    ".aiff": "audio/aiff",
    ".aif": "audio/aiff",
}

_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()


def media_type(path: Path) -> str:
    return MEDIA_TYPES.get(path.suffix.lower(), "application/octet-stream")


def _cache_lock(key: str) -> threading.Lock:
    with _locks_guard:
        return _locks.setdefault(key, threading.Lock())


def stream_path(source: Path, song_id: int, stem: str, tier: str) -> Path:
    """Path to serve for the requested tier, building the cache if needed."""
    if tier not in TIERS:
        return source  # "original" or unknown -> untouched source file
    cache = config.CACHE_DIR / str(song_id) / f"{stem}-{tier}.m4a"
    key = str(cache)
    with _cache_lock(key):
        if cache.exists() and cache.stat().st_mtime >= source.stat().st_mtime:
            return cache
        cache.parent.mkdir(parents=True, exist_ok=True)
        job_id = jobqueue.enqueue(
            "transcode", kind="cpu", payload={"stem": stem, "tier": tier},
            song_id=song_id, dedupe=False,
        )
        # executed inline (the request is waiting) but tracked in the Tasks tab
        if job_id:
            jobqueue.claim_specific(job_id)
        started = time.time()
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-v", "error", "-i", str(source), "-vn",
                 "-c:a", "aac", "-b:a", TIERS[tier], "-movflags", "+faststart",
                 str(cache)],
                capture_output=True, check=True, timeout=1800,
            )
            if job_id:
                jobqueue.finish(job_id, "succeeded",
                                message=f"transcoded in {time.time() - started:.1f}s")
            return cache
        except Exception as exc:
            if job_id:
                jobqueue.finish(job_id, "failed", error=str(exc))
            log.warning("transcode failed (%s); serving original", exc)
            cache.unlink(missing_ok=True)
            return source
