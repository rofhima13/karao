"use client";
// Full-screen band mode: acapella playback with an OSMD score cursor
// following via the MIDI tempo map; per-instrument pagination and a
// per-song sync offset (10.3-11.3).
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { api, getJSON, sendJSON, type SongDto } from "@/lib/api";
import type { OpenSheetMusicDisplay } from "opensheetmusicdisplay";

interface TempoEvent {
  tick: number;
  quarters: number;
  time: number;
  tempo: number;
}
interface TempoMap {
  syncOffset: number;
  events: TempoEvent[];
  duration: number;
}

function timeToQuarters(t: number, events: TempoEvent[]): number {
  if (!events.length || t <= 0) return 0;
  let seg = events[0];
  for (const ev of events) {
    if (ev.time <= t) seg = ev;
    else break;
  }
  return seg.quarters + (t - seg.time) / (seg.tempo / 1e6);
}

export default function BandPage() {
  const { id } = useParams<{ id: string }>();
  const audioRef = useRef<HTMLAudioElement>(null);
  const scoreRef = useRef<HTMLDivElement>(null);
  const osmdRef = useRef<OpenSheetMusicDisplay | null>(null);
  const lastQ = useRef(-1);

  const [song, setSong] = useState<SongDto | null>(null);
  const [tempoMap, setTempoMap] = useState<TempoMap | null>(null);
  const [offset, setOffset] = useState(0);
  const [instruments, setInstruments] = useState<string[]>([]);
  const [activeInstrument, setActiveInstrument] = useState<number>(-1); // -1 = all
  const [playing, setPlaying] = useState(false);
  const [time, setTime] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [scoreReady, setScoreReady] = useState(false);
  const [uploading, setUploading] = useState(false);

  const loadSong = useCallback(
    () => getJSON<SongDto>(`/api/songs/${id}`).then(setSong).catch((e) => setError(String(e))),
    [id]
  );

  useEffect(() => {
    loadSong();
  }, [loadSong]);

  // Load score + tempo map once the song has MIDI with a converted score.
  useEffect(() => {
    if (!song?.midi?.hasScore || !scoreRef.current) return;
    let disposed = false;
    (async () => {
      try {
        const [{ OpenSheetMusicDisplay }, xmlRes, tmap] = await Promise.all([
          import("opensheetmusicdisplay"),
          fetch(api(`/api/songs/${id}/musicxml`)),
          getJSON<TempoMap>(`/api/songs/${id}/tempo-map`),
        ]);
        if (disposed || !scoreRef.current) return;
        const osmd = new OpenSheetMusicDisplay(scoreRef.current, {
          autoResize: true,
          drawTitle: false,
          followCursor: true,
        });
        await osmd.load(await xmlRes.text());
        osmd.render();
        osmd.cursor.show();
        osmdRef.current = osmd;
        setTempoMap(tmap);
        setOffset(tmap.syncOffset ?? 0);
        setInstruments(
          osmd.Sheet.Instruments.map((ins, i) => ins.Name || `Instrument ${i + 1}`)
        );
        setScoreReady(true);
      } catch (e) {
        setError(`Score rendering failed: ${e}`);
      }
    })();
    return () => {
      disposed = true;
      osmdRef.current = null;
    };
  }, [song?.midi?.hasScore, id]);

  // Per-instrument pagination: toggle part visibility and re-render.
  function selectInstrument(index: number) {
    const osmd = osmdRef.current;
    if (!osmd) return;
    osmd.Sheet.Instruments.forEach((ins, i) => {
      ins.Visible = index === -1 || i === index;
    });
    osmd.render();
    osmd.cursor.show();
    lastQ.current = -1; // force a cursor re-sync from the top
    setActiveInstrument(index);
  }

  // Playback-follow loop: audio time (+ offset) -> quarter notes -> cursor.
  useEffect(() => {
    if (!scoreReady || !tempoMap) return;
    let raf: number;
    const tick = () => {
      const a = audioRef.current;
      const osmd = osmdRef.current;
      if (a && osmd) {
        setTime(a.currentTime);
        const q = timeToQuarters(a.currentTime + offset, tempoMap.events);
        const cursor = osmd.cursor;
        if (q < lastQ.current - 0.01) cursor.reset(); // seek backwards
        const it = () => cursor.Iterator;
        while (
          !it().EndReached &&
          it().CurrentEnrolledTimestamp.RealValue * 4 < q
        ) {
          cursor.next();
        }
        lastQ.current = q;
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [scoreReady, tempoMap, offset]);

  async function changeOffset(delta: number) {
    const value = Math.round((offset + delta) * 10) / 10;
    setOffset(value);
    lastQ.current = -1;
    try {
      await sendJSON(`/api/songs/${id}/midi`, "PATCH", { syncOffset: value });
    } catch {
      // best-effort persistence
    }
  }

  async function uploadMidi(file: File) {
    setUploading(true);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(api(`/api/songs/${id}/midi`), { method: "POST", body: form });
      if (!res.ok) throw new Error(await res.text());
      await loadSong();
    } catch (e) {
      setError(String(e));
    } finally {
      setUploading(false);
    }
  }

  const duration = song?.duration ?? 0;

  return (
    <div className="fullscreen">
      <div className="fs-top">
        <div>
          <strong>{song?.title}</strong>{" "}
          <span className="muted">{song?.artist} · band mode</span>
        </div>
        <Link className="btn" href="/">
          <span className="mi">close</span> Exit
        </Link>
      </div>

      {error && <p className="error">{error}</p>}

      {!song?.midi?.hasMidi ? (
        // "MIDI unavailable" state offering the upload action (10.4)
        <div className="karaoke-lines">
          <div>
            <p>No sheet music yet — upload a MIDI file for this song.</p>
            <input
              type="file"
              accept=".mid,.midi"
              disabled={uploading}
              onChange={(e) => e.target.files?.[0] && uploadMidi(e.target.files[0])}
            />
            {uploading && <p className="muted">Uploading & converting…</p>}
          </div>
        </div>
      ) : !song.midi.hasScore ? (
        <div className="karaoke-lines">
          <div>
            <p className="error">
              MIDI is stored but conversion to notation failed
              {song.midi.error ? `: ${song.midi.error}` : ""}.
            </p>
            <input
              type="file"
              accept=".mid,.midi"
              disabled={uploading}
              onChange={(e) => e.target.files?.[0] && uploadMidi(e.target.files[0])}
            />
          </div>
        </div>
      ) : (
        <>
          {instruments.length > 1 && (
            <div className="instrument-tabs">
              <button
                className={activeInstrument === -1 ? "active" : ""}
                onClick={() => selectInstrument(-1)}
              >
                All
              </button>
              {instruments.map((name, i) => (
                <button
                  key={i}
                  className={activeInstrument === i ? "active" : ""}
                  onClick={() => selectInstrument(i)}
                >
                  {name}
                </button>
              ))}
            </div>
          )}
          <div className="score-wrap" ref={scoreRef} />
        </>
      )}

      <div className="fs-controls">
        <button
          className="play-btn primary"
          onClick={() => {
            const a = audioRef.current;
            if (!a) return;
            if (a.paused) a.play();
            else a.pause();
          }}
        >
          <span className="mi">{playing ? "pause" : "play_arrow"}</span>
        </button>
        <input
          className="seekbar"
          type="range"
          min={0}
          max={duration || 0}
          step={0.1}
          value={Math.min(time, duration || 0)}
          onChange={(e) => {
            const a = audioRef.current;
            if (a) a.currentTime = Number(e.target.value);
          }}
        />
        <span className="muted">
          {Math.floor(time / 60)}:{String(Math.floor(time % 60)).padStart(2, "0")}
        </span>
        <span className="muted">offset {offset.toFixed(1)}s</span>
        <button onClick={() => changeOffset(-0.5)}>−0.5s</button>
        <button onClick={() => changeOffset(0.5)}>+0.5s</button>
      </div>

      <audio
        ref={audioRef}
        src={api(`/api/songs/${id}/audio/acapella`)}
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
        preload="auto"
      />
    </div>
  );
}
