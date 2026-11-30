"use client";
// Persistent now-playing bar plus a full-screen player overlay, both bound to
// the global PlayerProvider. Rendered from the app shell so they stay mounted
// and controllable across navigation.
import { useState } from "react";
import { api } from "@/lib/api";
import { usePlayer, type Stem } from "./PlayerProvider";
import StemPlayer from "./StemPlayer";

const STEM_LABELS: { stem: Stem; label: string }[] = [
  { stem: "original", label: "Original" },
  { stem: "instrumental", label: "Instrumental" },
  { stem: "acapella", label: "Acapella" },
];

function StemTabs() {
  const p = usePlayer();
  const ready = p.current?.stemsReady ?? false;
  return (
    <div className="stem-tabs">
      {STEM_LABELS.map(({ stem, label }) => {
        const disabled = stem !== "original" && !ready;
        return (
          <button
            key={stem}
            className={p.stem === stem ? "active" : ""}
            disabled={disabled}
            title={disabled ? "stems not ready yet" : undefined}
            onClick={() => p.setStem(stem)}
          >
            {label}
          </button>
        );
      })}
    </div>
  );
}

function fmt(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) seconds = 0;
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${String(s).padStart(2, "0")}`;
}

function Cover({ id, hasThumb, size }: { id: number; hasThumb: boolean; size: number }) {
  const [failed, setFailed] = useState(false);
  if (hasThumb && !failed) {
    // eslint-disable-next-line @next/next/no-img-element
    return (
      <img
        className="thumb"
        src={api(`/api/songs/${id}/thumb`)}
        alt=""
        style={{ width: size, height: size, fontSize: size / 2.6 }}
        onError={() => setFailed(true)}
      />
    );
  }
  return (
    <div className="thumb" style={{ width: size, height: size, fontSize: size / 2.6 }}>
      <span className="mi">music_note</span>
    </div>
  );
}

function Transport({ large = false }: { large?: boolean }) {
  const p = usePlayer();
  const repeatIcon = p.repeat === "one" ? "repeat_one" : "repeat";
  return (
    <div className={`transport${large ? " large" : ""}`}>
      <button
        className={`icon-btn${p.shuffle ? " on" : ""}`}
        aria-label="Shuffle"
        onClick={p.toggleShuffle}
      >
        <span className="mi">shuffle</span>
      </button>
      <button className="icon-btn" aria-label="Previous" onClick={p.prev}>
        <span className="mi">skip_previous</span>
      </button>
      <button
        className="play-btn primary"
        aria-label={p.playing ? "Pause" : "Play"}
        onClick={p.toggle}
      >
        <span className="mi">{p.playing ? "pause" : "play_arrow"}</span>
      </button>
      <button className="icon-btn" aria-label="Next" onClick={p.next}>
        <span className="mi">skip_next</span>
      </button>
      <button
        className={`icon-btn${p.repeat !== "off" ? " on" : ""}`}
        aria-label={`Repeat ${p.repeat}`}
        onClick={p.cycleRepeat}
      >
        <span className="mi">{repeatIcon}</span>
      </button>
    </div>
  );
}

export default function NowPlaying() {
  const p = usePlayer();
  const [full, setFull] = useState(false);
  const song = p.current;
  if (!song) return null;

  const dur = p.duration || song.duration || 0;
  const remaining = dur ? dur - p.time : 0;
  const progress = dur ? p.time / dur : 0;
  const seek = (f: number) => p.seek(f * dur);
  const title = song.title ?? song.relPath;

  return (
    <>
      <div className="now-bar">
        <button className="now-bar-meta" onClick={() => setFull(true)} aria-label="Open full-screen player">
          <Cover id={song.id} hasThumb={song.hasThumb} size={44} />
          <div style={{ minWidth: 0, textAlign: "left" }}>
            <div className="song-title now-title">{title}</div>
            <div className="song-artist">{song.artist ?? "Unknown artist"}</div>
          </div>
        </button>

        <div className="now-bar-center">
          <Transport />
          <div className="now-bar-seek">
            <span className="time">{fmt(p.time)}</span>
            <div className="wave-slot">
              <StemPlayer songId={song.id} stem={p.stem} progress={progress} onSeek={seek} height={36} />
            </div>
            <span className="time">-{fmt(remaining)}</span>
          </div>
        </div>

        <button className="icon-btn expand" onClick={() => setFull(true)} aria-label="Full screen">
          <span className="mi">fullscreen</span>
        </button>
      </div>

      {full && (
        <div className="fullscreen player-full">
          <div className="fs-top">
            <span className="muted">Now playing</span>
            <button className="btn" onClick={() => setFull(false)}>
              <span className="mi">close</span> Close
            </button>
          </div>

          <div className="player-full-body">
            <Cover id={song.id} hasThumb={song.hasThumb} size={280} />
            <div className="player-full-title">{title}</div>
            <div className="song-artist" style={{ fontSize: 18 }}>
              {song.artist ?? "Unknown artist"}
            </div>
            {song.album && <div className="song-album">{song.album}</div>}
          </div>

          <div className="player-full-controls">
            <StemTabs />
            <div className="now-bar-seek wide">
              <span className="time">{fmt(p.time)}</span>
              <div className="wave-slot">
                <StemPlayer songId={song.id} stem={p.stem} progress={progress} onSeek={seek} height={64} />
              </div>
              <span className="time">-{fmt(remaining)}</span>
            </div>
            <Transport large />
          </div>
        </div>
      )}
    </>
  );
}
