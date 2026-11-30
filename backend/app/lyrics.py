"""Lyric acquisition + word-level forced alignment (D6, tasks 8.1-8.3).

Text source priority: local .lrc next to the source file -> lrclib.net ->
Whisper transcription of the vocal stem. Whichever wins, WhisperX force-aligns
the text against the isolated vocal stem and we write word-timed (A2) LRC into
the mirrored output tree.
"""
import logging
import re
from pathlib import Path

import requests

from . import dao, gpu, paths

log = logging.getLogger("karao.lyrics")

LINE_TS = re.compile(r"\[(\d+):(\d{1,2}(?:\.\d+)?)\]")
WORD_TS = re.compile(r"<(\d+):(\d{1,2}(?:\.\d+)?)>")


def _ts_to_seconds(m: re.Match) -> float:
    return int(m.group(1)) * 60 + float(m.group(2))


def _fmt_ts(seconds: float) -> str:
    seconds = max(seconds, 0.0)
    m = int(seconds // 60)
    return f"{m:02d}:{seconds - m * 60:05.2f}"


def parse_lrc(text: str) -> list[dict]:
    """Parse (possibly line-timed) LRC into [{start|None, text}]."""
    lines = []
    for raw in text.splitlines():
        stamps = LINE_TS.findall(raw)
        body = LINE_TS.sub("", raw)
        body = WORD_TS.sub("", body).strip()
        if not body or body.startswith("["):  # metadata tags like [ar:...]
            continue
        if stamps:
            for mm, ss in stamps:
                lines.append({"start": int(mm) * 60 + float(ss), "text": body})
        else:
            lines.append({"start": None, "text": body})
    lines.sort(key=lambda l: (l["start"] is None, l["start"] or 0))
    return lines


# ------------------------------------------------------------ text sources

def _local_lrc(song: dict) -> list[dict] | None:
    source = paths.source_path(song["rel_path"])
    candidate = source.with_suffix(".lrc")
    if candidate.exists():
        log.info("using local LRC for %s", song["rel_path"])
        return parse_lrc(candidate.read_text(encoding="utf-8", errors="replace"))
    return None


def _lrclib(song: dict) -> list[dict] | None:
    params = {
        "artist_name": song.get("artist") or "",
        "track_name": song.get("title") or "",
        "album_name": song.get("album") or "",
    }
    if song.get("duration"):
        params["duration"] = int(song["duration"])
    try:
        resp = requests.get("https://lrclib.net/api/get", params=params, timeout=20)
        data = resp.json() if resp.status_code == 200 else None
        if data is None:
            resp = requests.get(
                "https://lrclib.net/api/search",
                params={"artist_name": params["artist_name"],
                        "track_name": params["track_name"]},
                timeout=20,
            )
            results = resp.json() if resp.status_code == 200 else []
            data = next((r for r in results if r.get("syncedLyrics") or r.get("plainLyrics")), None)
        if not data:
            return None
        text = data.get("syncedLyrics") or data.get("plainLyrics")
        if not text:
            return None
        log.info("fetched lyrics from lrclib for %s", song["rel_path"])
        return parse_lrc(text)
    except Exception as exc:
        log.warning("lrclib fetch failed for %s: %s", song["rel_path"], exc)
        return None


# --------------------------------------------------------------- alignment

def _load_audio(path: Path):
    import whisperx
    return whisperx.load_audio(str(path))


def _transcribe(audio, settings: dict) -> tuple[list[dict], str]:
    import whisperx
    device = gpu.device()
    compute = "float16" if device == "cuda" else "int8"
    model = whisperx.load_model(
        settings.get("whisper_model", "large-v3"), device, compute_type=compute
    )
    result = model.transcribe(audio, batch_size=8 if device == "cuda" else 2)
    segments = [
        {"start": s["start"], "end": s["end"], "text": s["text"].strip()}
        for s in result["segments"] if s.get("text", "").strip()
    ]
    return segments, result.get("language", "en")


def _segments_from_lines(lines: list[dict], duration: float) -> list[dict]:
    """Turn lyric lines into rough segments for forced alignment."""
    timed = all(l["start"] is not None for l in lines) and len(lines) > 0
    segments = []
    if timed:
        for i, line in enumerate(lines):
            end = lines[i + 1]["start"] if i + 1 < len(lines) else min(line["start"] + 8, duration)
            segments.append({"start": line["start"], "end": max(end, line["start"] + 0.5),
                             "text": line["text"]})
    else:
        # No timing at all: distribute lines evenly (best-effort; alignment
        # shifts words within these windows).
        n = max(len(lines), 1)
        for i, line in enumerate(lines):
            segments.append({
                "start": duration * i / n,
                "end": duration * (i + 1) / n,
                "text": line["text"],
            })
    return segments


def _align(segments: list[dict], audio, language: str) -> list[dict]:
    import whisperx
    device = gpu.device()
    model, meta = whisperx.load_align_model(language_code=language, device=device)
    result = whisperx.align(segments, model, meta, audio, device,
                            return_char_alignments=False)
    return result["segments"]


def _write_word_lrc(aligned: list[dict], dest: Path) -> bool:
    """Write enhanced (word-timed) LRC; returns whether word times exist."""
    out, any_words = [], False
    for seg in aligned:
        words = [w for w in seg.get("words", []) if w.get("start") is not None]
        if words:
            any_words = True
            parts = "".join(
                f"<{_fmt_ts(w['start'])}>{w['word'].strip()} " for w in words
            )
            out.append(f"[{_fmt_ts(words[0]['start'])}]{parts.rstrip()}")
        elif seg.get("text"):
            start = seg.get("start") or 0
            out.append(f"[{_fmt_ts(start)}]{seg['text'].strip()}")
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("\n".join(out) + "\n", encoding="utf-8")
    return any_words


# --------------------------------------------------------------------- job

def run_lyrics(job: dict, progress) -> str:
    song = dao.get_song(job["song_id"])
    if song is None:
        raise RuntimeError(f"song {job['song_id']} not found")
    art = paths.artifacts(song["rel_path"], song["ext"])
    vocal_stem = art["acapella"]
    if not vocal_stem.exists():
        raise RuntimeError("acapella stem missing; run separation first")
    duration = song.get("duration") or 0.0

    try:
        progress(0.05, "resolving lyric source")
        source = None
        lines = _local_lrc(song)
        if lines:
            source = "local_lrc"
        else:
            lines = _lrclib(song)
            if lines:
                source = "lrclib"

        progress(0.2, "loading vocal audio")
        audio = _load_audio(vocal_stem)
        settings = dao.get_settings()

        if lines:
            language = settings.get("lyrics_language", "en")
            segments = _segments_from_lines(lines, duration or len(audio) / 16000)
        else:
            progress(0.3, "transcribing vocals (no lyrics found)")
            segments, language = _transcribe(audio, settings)
            source = "whisper"
        if not segments:
            raise RuntimeError("no lyric text could be obtained")

        progress(0.6, "force-aligning words")
        aligned = _align(segments, audio, language)

        progress(0.9, "writing word-timed LRC")
        word_timed = _write_word_lrc(aligned, art["lyrics"])
        dao.upsert_lyrics(
            song["id"], source=source, status="ready",
            word_timed=int(word_timed),
            rel_path=paths.to_output_rel(art["lyrics"]), error=None,
        )
        return f"lyrics ready ({source}, {'word' if word_timed else 'line'}-timed)"
    except Exception as exc:
        dao.upsert_lyrics(song["id"], status="failed", error=str(exc))
        raise


def read_lyrics_json(song: dict) -> dict | None:
    """Parse the stored enhanced LRC into JSON for the karaoke UI."""
    art = paths.artifacts(song["rel_path"], song["ext"])
    if not art["lyrics"].exists():
        return None
    lines_out = []
    for raw in art["lyrics"].read_text(encoding="utf-8").splitlines():
        m = LINE_TS.search(raw)
        if not m:
            continue
        line_start = _ts_to_seconds(m)
        body = LINE_TS.sub("", raw)
        words = []
        tokens = re.split(r"(<\d+:\d{1,2}(?:\.\d+)?>)", body)
        current_t = line_start
        for tok in tokens:
            wm = WORD_TS.fullmatch(tok)
            if wm:
                current_t = _ts_to_seconds(wm)
            elif tok.strip():
                words.append({"t": round(current_t, 3), "w": tok.strip()})
        if words:
            lines_out.append({"start": line_start, "words": words})
    for i, line in enumerate(lines_out):  # word end = next word start
        wordlist = line["words"]
        for j, w in enumerate(wordlist):
            if j + 1 < len(wordlist):
                w["end"] = wordlist[j + 1]["t"]
            elif i + 1 < len(lines_out):
                w["end"] = lines_out[i + 1]["start"]
            else:
                w["end"] = w["t"] + 1.0
    return {"lines": lines_out}
