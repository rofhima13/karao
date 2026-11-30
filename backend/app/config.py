"""Environment-driven configuration with sane defaults.

All paths refer to locations inside the container; docker-compose maps the
operator's directories onto them. Defaults also work for bare local runs.
"""
import os
from pathlib import Path

INPUT_DIR = Path(os.environ.get("KARAO_INPUT_DIR", "/data/input"))
OUTPUT_DIR = Path(os.environ.get("KARAO_OUTPUT_DIR", "/data/output"))
DB_PATH = Path(os.environ.get("KARAO_DB_PATH", "/data/db/karao.db"))

API_HOST = os.environ.get("KARAO_API_HOST", "0.0.0.0")
API_PORT = int(os.environ.get("KARAO_API_PORT", "8000"))

# Cache for on-the-fly transcodes; lives under the output mount so it is
# disposable together with all other generated artifacts.
CACHE_DIR = OUTPUT_DIR / ".cache" / "transcode"

AUDIO_EXTENSIONS = {
    ".mp3", ".flac", ".m4a", ".aac", ".ogg", ".opus", ".wav", ".wma",
    ".aiff", ".aif",
}

COVER_ART_NAMES = [
    "cover", "folder", "front", "album", "art", "albumart",
]
IMAGE_EXTENSIONS = [".jpg", ".jpeg", ".png", ".webp"]

# Persisted-settings defaults (stored in the settings table on first boot).
DEFAULT_SETTINGS = {
    "auto_scan_enabled": "true",
    "auto_scan_interval_minutes": "60",
    "quality_tier": "original",          # original | high | medium | low
    "vocal_threshold": "0.08",           # RMS(vocals)/RMS(mix) below => no vocals
    "whisper_model": "large-v3",
    "demucs_model": "htdemucs",
}

# Number of concurrent CPU jobs in the worker (GPU jobs are serialized).
CPU_WORKERS = int(os.environ.get("KARAO_CPU_WORKERS", "2"))
