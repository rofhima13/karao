"""Mapping from an input song to its mirrored output directory and artifacts.

A source at <input>/Artist/Album/Track.flac gets all generated artifacts under
<output>/Artist/Album/Track/ (D3 in design.md).
"""
from pathlib import Path, PurePosixPath
from . import config


def source_path(rel_path: str) -> Path:
    return config.INPUT_DIR / rel_path


def song_output_dir(rel_path: str) -> Path:
    rel = PurePosixPath(rel_path)
    return config.OUTPUT_DIR / rel.parent / rel.stem


def artifacts(rel_path: str, ext: str) -> dict[str, Path]:
    """All artifact paths for a song; ext is the source extension (".mp3")."""
    out = song_output_dir(rel_path)
    return {
        "dir": out,
        "instrumental": out / f"instrumental{ext}",
        "acapella": out / f"acapella{ext}",
        "lyrics": out / "lyrics.lrc",
        "midi": out / "song.mid",
        "musicxml": out / "score.musicxml",
        "tempo_map": out / "tempo.json",
        "thumb": out / "thumb.jpg",
        "peaks_dir": out / "peaks",
        "peaks_original": out / "peaks" / "original.json",
        "peaks_instrumental": out / "peaks" / "instrumental.json",
        "peaks_acapella": out / "peaks" / "acapella.json",
    }


def to_output_rel(path: Path) -> str:
    return str(path.relative_to(config.OUTPUT_DIR))


def from_output_rel(rel: str) -> Path:
    return config.OUTPUT_DIR / rel
