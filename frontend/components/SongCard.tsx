"use client";
import Link from "next/link";
import { useState } from "react";
import { api, sendJSON, type SongDto } from "@/lib/api";
import StemPlayer from "./StemPlayer";
import { usePlayer, type Stem } from "./PlayerProvider";

interface Props {
  song: SongDto;
  /** Queue context this card belongs to (defaults to just this song). */
  queue?: SongDto[];
  index?: number;
}

const STEM_LABELS: { stem: Stem; label: string }[] = [
  { stem: "original", label: "Original" },
  { stem: "instrumental", label: "Instrumental" },
  { stem: "acapella", label: "Acapella" },
];

export default function SongCard({ song: initial, queue, index = 0 }: Props) {
  const [song, setSong] = useState(initial);
  const [thumbFailed, setThumbFailed] = useState(false);
  const player = usePlayer();

  const noVocals = song.vocalStatus === "no_vocals";
  const isActive = player.current?.id === song.id;
  const effQueue = queue ?? [song];
  const effIndex = queue ? index : 0;
  const duration = song.duration ?? player.duration ?? 0;

  async function setOverride(value: string | null) {
    const updated = await sendJSON<SongDto>(`/api/songs/${song.id}/override`, "POST", {
      override: value,
    });
    setSong(updated);
  }

  function selectStem(stem: Stem) {
    if (stem !== "original" && !song.stemsReady) return;
    if (isActive) player.setStem(stem);
    else player.loadQueue(effQueue, effIndex, stem);
  }

  function togglePlay() {
    if (isActive) player.toggle();
    else player.loadQueue(effQueue, effIndex, "original");
  }

  function seek(fraction: number) {
    if (isActive) player.seek(fraction * (player.duration || duration));
    else {
      player.loadQueue(effQueue, effIndex, "original");
      if (duration) player.seek(fraction * duration);
    }
  }

  const karaokeReady = song.stemsReady && song.lyrics?.status === "ready";
  const progress = isActive && player.duration ? player.time / player.duration : 0;
  const playing = isActive && player.playing;

  return (
    <div className={`song-card${isActive ? " active" : ""}`}>
      <div className="song-head">
        {song.hasThumb && !thumbFailed ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img
            className="thumb"
            src={api(`/api/songs/${song.id}/thumb`)}
            alt=""
            onError={() => setThumbFailed(true)}
          />
        ) : (
          <div className="thumb"><span className="mi">music_note</span></div>
        )}
        <div style={{ flex: 1, minWidth: 0 }}>
          <div className="row spread">
            <div>
              <div className="song-title">{song.title ?? song.relPath}</div>
              <div className="song-artist">
                {song.artist ?? "Unknown artist"}
                {song.album ? ` · ${song.album}` : ""}
              </div>
            </div>
            <div className="row">
              {noVocals && <span className="badge">instrumental</span>}
              {song.vocalOverride && <span className="badge">override</span>}
              <Link
                className="btn"
                aria-disabled={!karaokeReady}
                style={!karaokeReady ? { opacity: 0.4, pointerEvents: "none" } : undefined}
                href={`/karaoke/${song.id}`}
              >
                <span className="mi">mic</span> Karaoke
              </Link>
              <Link
                className="btn"
                aria-disabled={!song.stemsReady}
                style={!song.stemsReady ? { opacity: 0.4, pointerEvents: "none" } : undefined}
                href={`/band/${song.id}`}
              >
                <span className="mi">queue_music</span> Band
              </Link>
            </div>
          </div>
          <div className="muted" style={{ marginTop: 4 }}>
            {song.relPath}
            {" · "}
            {song.vocalOverride ? (
              <a onClick={() => setOverride(null)} style={{ cursor: "pointer" }}>
                clear override
              </a>
            ) : noVocals ? (
              <a onClick={() => setOverride("force_vocals")} style={{ cursor: "pointer" }}>
                process anyway
              </a>
            ) : (
              <a
                onClick={() => setOverride("force_instrumental")}
                style={{ cursor: "pointer" }}
              >
                mark as instrumental
              </a>
            )}
          </div>
        </div>
      </div>

      <div className="stem-row">
        <button
          className="play-btn"
          aria-label={playing ? "Pause" : "Play"}
          onClick={togglePlay}
        >
          <span className="mi">{playing ? "pause" : "play_arrow"}</span>
        </button>
        <div className="stem-tabs">
          {STEM_LABELS.map(({ stem, label }) => {
            const disabled = stem !== "original" && !song.stemsReady;
            const selected = isActive && player.stem === stem;
            return (
              <button
                key={stem}
                className={selected ? "active" : ""}
                disabled={disabled}
                title={disabled ? "stems not ready yet" : undefined}
                onClick={() => selectStem(stem)}
              >
                {label}
              </button>
            );
          })}
        </div>
      </div>
      <StemPlayer
        songId={song.id}
        stem={isActive ? player.stem : "original"}
        progress={progress}
        onSeek={seek}
      />
    </div>
  );
}
