"""Probing, tag/cover-art extraction, thumbnails, and vocal-name heuristics."""
import json
import logging
import re
import subprocess
from pathlib import Path
from typing import Optional

from . import config

log = logging.getLogger("karao.metadata")

# Filename/tag phrases that indicate an already-instrumental track (D5).
INSTRUMENTAL_PATTERNS = re.compile(
    r"instrumental|karaoke|off[ \-_]?vocal|no[ \-_]?vocals?|backing[ \-_]?track",
    re.IGNORECASE,
)


def probe(path: Path) -> dict:
    """ffprobe the file; returns {codec, duration, container} (empty on failure)."""
    try:
        out = subprocess.run(
            ["ffprobe", "-v", "error", "-print_format", "json",
             "-show_format", "-show_streams", str(path)],
            capture_output=True, check=True, timeout=60,
        ).stdout
        data = json.loads(out)
        audio = next(
            (s for s in data.get("streams", []) if s.get("codec_type") == "audio"),
            {},
        )
        return {
            "codec": audio.get("codec_name"),
            "duration": float(data.get("format", {}).get("duration") or 0) or None,
            "container": data.get("format", {}).get("format_name"),
        }
    except Exception as exc:
        log.warning("probe failed for %s: %s", path, exc)
        return {}


def read_tags(path: Path) -> dict:
    """Title/artist/album from tags, falling back to filename parsing."""
    title = artist = album = None
    try:
        import mutagen
        f = mutagen.File(path, easy=True)
        if f and f.tags:
            def first(key):
                v = f.tags.get(key)
                return str(v[0]) if v else None
            title, artist, album = first("title"), first("artist"), first("album")
    except Exception as exc:
        log.warning("tag read failed for %s: %s", path, exc)

    if not title:
        # "Artist - Title.ext" convention, else bare stem.
        stem = path.stem
        if " - " in stem and not artist:
            artist, _, title = stem.partition(" - ")
            artist, title = artist.strip(), title.strip()
        else:
            title = stem
    return {"title": title, "artist": artist, "album": album}


def _embedded_art(path: Path) -> Optional[bytes]:
    try:
        import mutagen
        from mutagen.flac import FLAC
        from mutagen.mp4 import MP4
        f = mutagen.File(path)
        if f is None:
            return None
        if isinstance(f, FLAC) and f.pictures:
            return f.pictures[0].data
        if isinstance(f, MP4):
            covr = f.tags.get("covr") if f.tags else None
            if covr:
                return bytes(covr[0])
        if f.tags:
            for key in f.tags.keys():
                if key.startswith("APIC"):  # ID3
                    return f.tags[key].data
            pics = getattr(f, "pictures", None)
            if pics:
                return pics[0].data
    except Exception as exc:
        log.debug("embedded art read failed for %s: %s", path, exc)
    return None


def _folder_art(path: Path) -> Optional[Path]:
    folder = path.parent
    candidates = []
    for img in sorted(folder.iterdir()):
        if img.suffix.lower() in config.IMAGE_EXTENSIONS:
            rank = next(
                (i for i, name in enumerate(config.COVER_ART_NAMES)
                 if img.stem.lower().startswith(name)),
                len(config.COVER_ART_NAMES),
            )
            candidates.append((rank, img))
    if candidates:
        return sorted(candidates, key=lambda c: c[0])[0][1]
    return None


def make_thumbnail(source: Path, thumb_path: Path, size: int = 400) -> bool:
    """Write a JPEG thumbnail from embedded tag art or a folder image."""
    thumb_path.parent.mkdir(parents=True, exist_ok=True)
    art = _embedded_art(source)
    tmp_in: Optional[Path] = None
    if art is not None:
        tmp_in = thumb_path.with_suffix(".src")
        tmp_in.write_bytes(art)
        src = tmp_in
    else:
        folder_img = _folder_art(source)
        if folder_img is None:
            return False
        src = folder_img
    try:
        subprocess.run(
            ["ffmpeg", "-y", "-v", "error", "-i", str(src),
             "-vf", f"scale='min({size},iw)':-2", "-frames:v", "1",
             str(thumb_path)],
            capture_output=True, check=True, timeout=60,
        )
        return thumb_path.exists()
    except Exception as exc:
        log.warning("thumbnail failed for %s: %s", source, exc)
        return False
    finally:
        if tmp_in is not None:
            tmp_in.unlink(missing_ok=True)


def looks_instrumental(path: Path, tags: dict) -> bool:
    """Cheap heuristic gate for 'instrumental/karaoke' naming (task 4.4)."""
    haystacks = [path.name, tags.get("title") or "", tags.get("album") or ""]
    return any(INSTRUMENTAL_PATTERNS.search(h) for h in haystacks)
