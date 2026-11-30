"""User-uploaded MIDI: storage, MusicXML conversion, tempo map (D8, group 10)."""
import json
import logging
import shutil
import subprocess
from pathlib import Path

from . import dao, paths

log = logging.getLogger("karao.midi")

DEFAULT_TEMPO = 500000  # microseconds per quarter note (120 BPM)


def _convert_music21(mid: Path, xml: Path) -> None:
    from music21 import converter
    score = converter.parse(str(mid))
    score.write("musicxml", fp=str(xml))


def _convert_musescore(mid: Path, xml: Path) -> bool:
    for exe in ("mscore", "musescore", "mscore3", "musescore3", "mscore4"):
        binary = shutil.which(exe)
        if binary:
            subprocess.run([binary, "-o", str(xml), str(mid)],
                           capture_output=True, check=True, timeout=300)
            return xml.exists()
    return False


def build_tempo_map(mid_path: Path) -> dict:
    """Tempo map for audio-time <-> score-position sync in the frontend.

    events: [{tick, quarters, time, tempo}] sorted by tick; frontend converts a
    playback time to quarter-note position by locating the segment and
    interpolating.
    """
    import mido
    mid = mido.MidiFile(str(mid_path))
    ppq = mid.ticks_per_beat or 480

    changes = []  # (absolute_tick, tempo)
    for track in mid.tracks:
        tick = 0
        for msg in track:
            tick += msg.time
            if msg.type == "set_tempo":
                changes.append((tick, msg.tempo))
    changes.sort()
    if not changes or changes[0][0] > 0:
        changes.insert(0, (0, changes[0][1] if changes else DEFAULT_TEMPO))

    events, seconds, prev_tick, prev_tempo = [], 0.0, 0, changes[0][1]
    for tick, tempo in changes:
        seconds += (tick - prev_tick) / ppq * prev_tempo / 1e6
        events.append({
            "tick": tick,
            "quarters": tick / ppq,
            "time": round(seconds, 6),
            "tempo": tempo,
        })
        prev_tick, prev_tempo = tick, tempo

    total_ticks = max(
        (sum(m.time for m in track) for track in mid.tracks), default=0
    )
    last = events[-1]
    duration = last["time"] + (total_ticks - last["tick"]) / ppq * last["tempo"] / 1e6

    tracks = []
    for i, track in enumerate(mid.tracks):
        name = next((m.name for m in track if m.type == "track_name"), None)
        has_notes = any(m.type == "note_on" for m in track)
        if has_notes:
            tracks.append({"index": i, "name": name or f"Track {i + 1}"})

    return {
        "ppq": ppq,
        "events": events,
        "duration": round(duration, 3),
        "total_quarters": total_ticks / ppq,
        "tracks": tracks,
    }


def store_upload(song: dict, data: bytes) -> dict:
    """Save uploaded MIDI to the mirrored output dir, convert, persist (10.1/10.2)."""
    art = paths.artifacts(song["rel_path"], song["ext"])
    art["dir"].mkdir(parents=True, exist_ok=True)
    art["midi"].write_bytes(data)

    error = None
    try:
        try:
            _convert_music21(art["midi"], art["musicxml"])
        except Exception as exc:
            log.warning("music21 conversion failed (%s); trying MuseScore", exc)
            if not _convert_musescore(art["midi"], art["musicxml"]):
                raise
    except Exception as exc:
        error = f"MusicXML conversion failed: {exc}"

    tempo_map = None
    try:
        tempo_map = build_tempo_map(art["midi"])
        art["tempo_map"].write_text(json.dumps(tempo_map))
    except Exception as exc:
        error = (error + "; " if error else "") + f"tempo map failed: {exc}"

    dao.upsert_midi(
        song["id"], paths.to_output_rel(art["midi"]),
        musicxml_rel_path=paths.to_output_rel(art["musicxml"]) if art["musicxml"].exists() else None,
        tempo_map_rel_path=paths.to_output_rel(art["tempo_map"]) if art["tempo_map"].exists() else None,
        error=error,
    )
    return dao.get_midi(song["id"])
