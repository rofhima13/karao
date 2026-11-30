"""FastAPI application: library, streaming, jobs, settings, lyrics, MIDI, WS."""
import asyncio
import json
import logging
import time
from pathlib import PurePosixPath
from typing import Optional

from fastapi import FastAPI, HTTPException, Request, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse

from . import config, dao, db, jobqueue, lyrics as lyrics_mod, midi as midi_mod, paths, peaks, transcode

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("karao.api")

CHUNK = 1024 * 1024


# ------------------------------------------------------------ WebSocket hub

class JobsHub:
    """Broadcasts job rows changed since each poll tick to connected clients."""

    def __init__(self) -> None:
        self.clients: set[WebSocket] = set()
        self.cursor = 0.0

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self.clients.add(ws)
        await ws.send_text(json.dumps({"type": "snapshot", "jobs": jobqueue.list_jobs()}))

    def disconnect(self, ws: WebSocket) -> None:
        self.clients.discard(ws)

    async def poll_loop(self) -> None:
        self.cursor = time.time()
        while True:
            try:
                if self.clients:
                    changed = jobqueue.jobs_updated_since(self.cursor)
                    if changed:
                        self.cursor = max(j["updated_at"] for j in changed)
                        payload = json.dumps({"type": "update", "jobs": changed})
                        for ws in list(self.clients):
                            try:
                                await ws.send_text(payload)
                            except Exception:
                                self.disconnect(ws)
            except Exception:
                log.exception("jobs poll tick failed")
            await asyncio.sleep(1.0)


hub = JobsHub()


async def _lifespan(app: FastAPI):
    db.init_db()
    # Index the library on first boot so songs are available without a manual
    # scan. Skipped when songs already exist (they persist in the db volume),
    # and dedupe drops it if the worker's scheduler already queued one.
    try:
        if dao.song_count() == 0:
            job_id = jobqueue.enqueue("scan", kind="cpu", priority=50)
            if job_id is not None:
                log.info("empty library on startup — enqueued initial scan (job %s)", job_id)
    except Exception:
        log.exception("initial-scan check failed")
    task = asyncio.create_task(hub.poll_loop())
    yield
    task.cancel()


app = FastAPI(title="Karao", lifespan=_lifespan)
app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
)


# ------------------------------------------------------------------- helpers

def _song_or_404(song_id: int) -> dict:
    song = dao.get_song(song_id)
    if song is None or song["status"] == "missing":
        raise HTTPException(404, "song not found")
    return song


def _song_dto(song: dict) -> dict:
    stems_ready = dao.stems_current(song)
    lyr = dao.get_lyrics(song["id"])
    mid = dao.get_midi(song["id"])
    return {
        "id": song["id"],
        "relPath": song["rel_path"],
        "title": song["title"],
        "artist": song["artist"],
        "album": song["album"],
        "duration": song["duration"],
        "ext": song["ext"],
        "status": song["status"],
        "vocalStatus": song["vocal_status"],
        "vocalSource": song["vocal_source"],
        "vocalRatio": song["vocal_ratio"],
        "vocalOverride": song["vocal_override"],
        "hasThumb": bool(song["has_thumb"]),
        "stemsReady": stems_ready,
        "lyrics": {"status": lyr["status"], "source": lyr["source"],
                   "wordTimed": bool(lyr["word_timed"])} if lyr else None,
        "midi": {"hasMidi": True, "hasScore": bool(mid["musicxml_rel_path"]),
                 "syncOffset": mid["sync_offset"], "error": mid["error"]} if mid else None,
    }


def _range_response(path, request: Request, media_type: str):
    """Range-capable file streaming (206 partial content) for audio seeking."""
    if not path.exists():
        raise HTTPException(404, "file not found")
    file_size = path.stat().st_size
    range_header = request.headers.get("range")
    start, end = 0, file_size - 1
    status = 200
    if range_header and range_header.startswith("bytes="):
        try:
            spec = range_header[6:].split(",")[0].strip()
            s, _, e = spec.partition("-")
            if s:
                start = int(s)
                end = int(e) if e else file_size - 1
            elif e:  # suffix range: last N bytes
                start = max(file_size - int(e), 0)
            end = min(end, file_size - 1)
            if start > end:
                raise ValueError
            status = 206
        except ValueError:
            raise HTTPException(416, "invalid range")

    def iter_file(s: int, e: int):
        with open(path, "rb") as f:
            f.seek(s)
            remaining = e - s + 1
            while remaining > 0:
                chunk = f.read(min(CHUNK, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk

    headers = {
        "accept-ranges": "bytes",
        "content-length": str(end - start + 1),
    }
    if status == 206:
        headers["content-range"] = f"bytes {start}-{end}/{file_size}"
    return StreamingResponse(iter_file(start, end), status_code=status,
                             media_type=media_type, headers=headers)


# --------------------------------------------------------------------- routes

@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/library")
def library(path: str = ""):
    """Folder-mirrored browse: subfolders + songs directly under `path`."""
    prefix = PurePosixPath(path) if path else None
    folders: set[str] = set()
    songs = []
    for song in dao.list_songs():
        rel = PurePosixPath(song["rel_path"])
        parent = rel.parent
        if prefix is None or str(prefix) == ".":
            if str(parent) == ".":
                songs.append(_song_dto(song))
            else:
                folders.add(rel.parts[0])
        else:
            try:
                remainder = rel.relative_to(prefix)
            except ValueError:
                continue
            if len(remainder.parts) == 1:
                songs.append(_song_dto(song))
            else:
                folders.add(remainder.parts[0])
    return {"path": path, "folders": sorted(folders), "songs": songs}


@app.get("/api/tracks")
def tracks(search: str = "", sort: str = "title", album: str = "", artist: str = ""):
    """Flat, searchable/sortable track listing across the whole library."""
    songs = dao.search_songs(search=search, sort=sort, album=album, artist=artist)
    return {"songs": [_song_dto(s) for s in songs]}


@app.get("/api/albums")
def albums(search: str = ""):
    """Albums grouped from song metadata, each with a count and cover song."""
    return {"albums": [
        {"album": r["album"], "artist": r["artist"], "artistCount": r["artist_count"],
         "count": r["count"], "thumbSongId": r["thumb_song_id"]}
        for r in dao.list_albums(search)
    ]}


@app.get("/api/artists")
def artists(search: str = ""):
    """Artists grouped from song metadata, each with a count and cover song."""
    return {"artists": [
        {"artist": r["artist"], "albumCount": r["album_count"],
         "count": r["count"], "thumbSongId": r["thumb_song_id"]}
        for r in dao.list_artists(search)
    ]}


@app.get("/api/songs/{song_id}")
def song_detail(song_id: int):
    return _song_dto(_song_or_404(song_id))


@app.get("/api/songs/{song_id}/thumb")
def song_thumb(song_id: int):
    song = _song_or_404(song_id)
    thumb = paths.artifacts(song["rel_path"], song["ext"])["thumb"]
    if not thumb.exists():
        raise HTTPException(404, "no thumbnail")
    return FileResponse(thumb, media_type="image/jpeg")


@app.get("/api/songs/{song_id}/peaks/{stem}")
def song_peaks(song_id: int, stem: str):
    song = _song_or_404(song_id)
    art = paths.artifacts(song["rel_path"], song["ext"])
    key = f"peaks_{stem}"
    if key not in art:
        raise HTTPException(400, "unknown stem")
    peaks_path = art[key]
    if not peaks_path.exists():
        if stem == "original":  # lazy compute so unprocessed songs still play
            source = paths.source_path(song["rel_path"])
            if not source.exists():
                raise HTTPException(404, "source missing")
            peaks.compute_file_peaks(source, peaks_path)
        else:
            raise HTTPException(404, "peaks not generated yet")
    return Response(peaks_path.read_bytes(), media_type="application/json")


@app.get("/api/songs/{song_id}/audio/{stem}")
def song_audio(song_id: int, stem: str, request: Request,
               quality: Optional[str] = None):
    song = _song_or_404(song_id)
    art = paths.artifacts(song["rel_path"], song["ext"])
    if stem == "original":
        source = paths.source_path(song["rel_path"])  # never generated (spec)
    elif stem in ("instrumental", "acapella"):
        source = art[stem]
    else:
        raise HTTPException(400, "unknown stem")
    if not source.exists():
        raise HTTPException(404, f"{stem} not available")

    tier = quality or dao.get_setting("quality_tier")
    serve = transcode.stream_path(source, song_id, stem, tier)
    return _range_response(serve, request, transcode.media_type(serve))


@app.post("/api/songs/{song_id}/override")
async def set_override(song_id: int, body: dict):
    song = _song_or_404(song_id)
    override = body.get("override")
    if override not in (None, "force_vocals", "force_instrumental"):
        raise HTTPException(400, "invalid override")
    dao.update_song(song_id, vocal_override=override)
    if override == "force_vocals" and not dao.stems_current(song):
        jobqueue.enqueue("separate", kind="gpu", song_id=song_id)
    return _song_dto(dao.get_song(song_id))


@app.get("/api/songs/{song_id}/lyrics")
def song_lyrics(song_id: int):
    song = _song_or_404(song_id)
    data = lyrics_mod.read_lyrics_json(song)
    meta = dao.get_lyrics(song_id)
    if data is None:
        raise HTTPException(404, "lyrics not available")
    return {"meta": {"source": meta["source"], "wordTimed": bool(meta["word_timed"])}
            if meta else None, **data}


@app.post("/api/songs/{song_id}/midi")
async def upload_midi(song_id: int, file: UploadFile):
    song = _song_or_404(song_id)
    data = await file.read()
    if not data or not (data.startswith(b"MThd")):
        raise HTTPException(400, "not a MIDI file")
    record = midi_mod.store_upload(song, data)
    return _song_dto(dao.get_song(song_id)) | {"midiError": record.get("error")}


@app.patch("/api/songs/{song_id}/midi")
async def patch_midi(song_id: int, body: dict):
    _song_or_404(song_id)
    if dao.get_midi(song_id) is None:
        raise HTTPException(404, "no MIDI uploaded")
    if "syncOffset" in body:
        dao.update_midi(song_id, sync_offset=float(body["syncOffset"]))
    return dao.get_midi(song_id)


@app.get("/api/songs/{song_id}/musicxml")
def get_musicxml(song_id: int):
    _song_or_404(song_id)
    record = dao.get_midi(song_id)
    if not record or not record["musicxml_rel_path"]:
        raise HTTPException(404, "no score available")
    return FileResponse(paths.from_output_rel(record["musicxml_rel_path"]),
                        media_type="application/vnd.recordare.musicxml+xml")


@app.get("/api/songs/{song_id}/tempo-map")
def get_tempo_map(song_id: int):
    _song_or_404(song_id)
    record = dao.get_midi(song_id)
    if not record or not record["tempo_map_rel_path"]:
        raise HTTPException(404, "no tempo map available")
    data = json.loads(paths.from_output_rel(record["tempo_map_rel_path"]).read_text())
    return {"syncOffset": record["sync_offset"], **data}


@app.post("/api/scan")
def trigger_scan():
    job_id = jobqueue.enqueue("scan", kind="cpu", priority=50)
    return {"enqueued": job_id is not None, "jobId": job_id}


@app.get("/api/jobs")
def list_jobs():
    return {"jobs": jobqueue.list_jobs()}


@app.get("/api/jobs/{job_id}")
def job_detail(job_id: int):
    job = jobqueue.get_job(job_id)
    if job is None:
        raise HTTPException(404, "job not found")
    return job


@app.get("/api/settings")
def get_settings():
    return dao.get_settings()


@app.put("/api/settings")
async def put_settings(body: dict):
    allowed = set(config.DEFAULT_SETTINGS) | {"lyrics_language"}
    unknown = set(body) - allowed
    if unknown:
        raise HTTPException(400, f"unknown settings: {sorted(unknown)}")
    dao.set_settings({k: str(v) for k, v in body.items()})
    return dao.get_settings()


@app.websocket("/ws/jobs")
async def ws_jobs(ws: WebSocket):
    await hub.connect(ws)
    try:
        while True:
            await ws.receive_text()  # keepalive pings from the client
    except WebSocketDisconnect:
        hub.disconnect(ws)
