"use client";
// Full-screen karaoke: instrumental playback drives a word-by-word fill
// synced to the aligned lyric timestamps (9.1-9.3).
import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { api, getJSON, type SongDto } from "@/lib/api";

// Enter the outro this long after the final lyric's end, so the last word's
// fill finishes before the lyrics fade.
const OUTRO_BUFFER = 0.3;

function fmtTime(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) seconds = 0;
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

interface Word {
  t: number;
  end: number;
  w: string;
}
interface Line {
  start: number;
  words: Word[];
}
interface Lyrics {
  lines: Line[];
}

function KaraokeWord({ word, time }: { word: Word; time: number }) {
  const span = Math.max(word.end - word.t, 0.05);
  const p = Math.min(Math.max((time - word.t) / span, 0), 1) * 100;
  return (
    <span
      className="k-word"
      style={{
        backgroundImage: `linear-gradient(90deg, #f4f5f7 ${p}%, #555c6e ${p}%)`,
      }}
    >
      {word.w}{" "}
    </span>
  );
}

export default function KaraokePage() {
  const { id } = useParams<{ id: string }>();
  const audioRef = useRef<HTMLAudioElement>(null);
  const [song, setSong] = useState<SongDto | null>(null);
  const [lyrics, setLyrics] = useState<Lyrics | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [time, setTime] = useState(0);
  const [playing, setPlaying] = useState(false);
  const [thumbFailed, setThumbFailed] = useState(false);

  useEffect(() => {
    getJSON<SongDto>(`/api/songs/${id}`).then(setSong).catch((e) => setError(String(e)));
    getJSON<Lyrics>(`/api/songs/${id}/lyrics`).then(setLyrics).catch((e) => setError(String(e)));
  }, [id]);

  // rAF clock: re-render from audio.currentTime so seeks re-sync the fill.
  useEffect(() => {
    let raf: number;
    const tick = () => {
      const a = audioRef.current;
      if (a) setTime(a.currentTime);
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, []);

  const lines = lyrics?.lines ?? [];
  let currentIdx = -1;
  for (let i = 0; i < lines.length; i++) {
    if (lines[i].start <= time) currentIdx = i;
    else break;
  }
  const prev = lines[currentIdx - 1];
  const current = lines[currentIdx];
  const next = lines[currentIdx + 1];
  const duration = song?.duration ?? audioRef.current?.duration ?? 0;

  // End of the final lyric line: the moment there is nothing left to sing.
  const lastLyricEnd = useMemo(() => {
    const ls = lyrics?.lines ?? [];
    if (!ls.length) return null;
    const last = ls[ls.length - 1];
    const ends = last.words.map((w) => w.end).filter((e) => Number.isFinite(e) && e > 0);
    return ends.length ? Math.max(...ends) : last.start;
  }, [lyrics]);

  // Outro is derived from `time` each frame, so seeking back clears it (revert
  // is automatic). Not armed for songs without displayable lyrics.
  const outro = lastLyricEnd != null && time >= lastLyricEnd + OUTRO_BUFFER;

  return (
    <div className={`fullscreen${outro ? " karaoke-outro" : ""}`}>
      <div className="fs-top">
        <div className="now-playing-card">
          {song?.hasThumb && !thumbFailed ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              className="thumb"
              src={api(`/api/songs/${id}/thumb`)}
              alt=""
              onError={() => setThumbFailed(true)}
            />
          ) : (
            <div className="thumb"><span className="mi">music_note</span></div>
          )}
          <div style={{ minWidth: 0 }}>
            <div className="song-title">{song?.title}</div>
            <div className="song-artist">{song?.artist}</div>
            {song?.album && <div className="song-album">{song.album}</div>}
            {outro && (
              <div className="np-extra">
                {duration ? <span>{fmtTime(duration)}</span> : null}
                {song?.ext && <span>{song.ext.replace(".", "").toUpperCase()}</span>}
              </div>
            )}
          </div>
        </div>
        <Link className="btn" href="/">
          <span className="mi">close</span> Exit
        </Link>
      </div>

      {error && <p className="error">{error}</p>}

      <div className="karaoke-lines">
        <div className="k-line">{prev?.words.map((w) => w.w).join(" ")}</div>
        <div className="k-line current">
          {current ? (
            current.words.map((w, i) => <KaraokeWord key={i} word={w} time={time} />)
          ) : (
            <span className="muted mi">music_note</span>
          )}
        </div>
        <div className="k-line">{next?.words.map((w) => w.w).join(" ")}</div>
      </div>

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
      </div>

      <audio
        ref={audioRef}
        src={api(`/api/songs/${id}/audio/instrumental`)}
        onPlay={() => setPlaying(true)}
        onPause={() => setPlaying(false)}
        preload="auto"
      />
    </div>
  );
}
