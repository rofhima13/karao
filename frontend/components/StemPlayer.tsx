"use client";
// Controlled waveform view: renders precomputed peaks on a canvas, paints the
// played portion bright and the remainder dim from a `progress` prop, and emits
// seek intents. It owns no playback — the global PlayerProvider is the single
// source of truth for position, so library rows and the player seek bar stay in
// sync for the active song.
import { useCallback, useEffect, useRef, useState } from "react";
import { getJSON } from "@/lib/api";

interface Props {
  songId: number;
  stem: "original" | "instrumental" | "acapella";
  /** 0..1 playhead position to render (usually player.time / duration). */
  progress: number;
  /** Called with a 0..1 fraction when the user clicks/drags the waveform. */
  onSeek: (fraction: number) => void;
  height?: number;
}

const WAVE = "#3a3f4a";
const PROGRESS = "#e9ebef";

export default function StemPlayer({ songId, stem, progress, onSeek, height = 56 }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [peaks, setPeaks] = useState<number[] | null>(null);

  useEffect(() => {
    let cancelled = false;
    getJSON<{ duration: number; peaks: number[] }>(`/api/songs/${songId}/peaks/${stem}`)
      .then((d) => {
        if (!cancelled) setPeaks(d.peaks);
      })
      .catch(() => {
        if (!cancelled) setPeaks(null);
      });
    return () => {
      cancelled = true;
    };
  }, [songId, stem]);

  // Draw bars, with everything left of the playhead in the progress colour.
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const dpr = window.devicePixelRatio || 1;
    const cssW = canvas.clientWidth || 600;
    const cssH = height;
    canvas.width = Math.max(1, Math.floor(cssW * dpr));
    canvas.height = Math.floor(cssH * dpr);
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.scale(dpr, dpr);
    ctx.clearRect(0, 0, cssW, cssH);

    const data = peaks ?? [];
    const mid = cssH / 2;
    const barW = 2;
    const gap = 1;
    const step = barW + gap;
    const bars = Math.max(1, Math.floor(cssW / step));
    const bucket = data.length / bars || 1;
    let max = 0;
    for (const v of data) if (Math.abs(v) > max) max = Math.abs(v);
    const norm = max > 0 ? 1 / max : 1;
    const cutoff = Math.min(Math.max(progress, 0), 1) * cssW;

    for (let i = 0; i < bars; i++) {
      const start = Math.floor(i * bucket);
      const end = Math.floor((i + 1) * bucket);
      let peak = 0;
      for (let j = start; j < end; j++) {
        const a = Math.abs(data[j] ?? 0);
        if (a > peak) peak = a;
      }
      const h = data.length ? Math.max(2, peak * norm * (cssH - 4)) : 2;
      const x = i * step;
      ctx.fillStyle = x < cutoff ? PROGRESS : WAVE;
      ctx.fillRect(x, mid - h / 2, barW, h);
    }
  }, [peaks, progress, height]);

  const seekFromEvent = useCallback(
    (clientX: number) => {
      const canvas = canvasRef.current;
      if (!canvas) return;
      const rect = canvas.getBoundingClientRect();
      const f = (clientX - rect.left) / rect.width;
      onSeek(Math.min(Math.max(f, 0), 1));
    },
    [onSeek],
  );

  return (
    <canvas
      ref={canvasRef}
      className="stem-wave"
      style={{ height, width: "100%", cursor: "pointer", display: "block" }}
      onPointerDown={(e) => {
        (e.target as HTMLElement).setPointerCapture?.(e.pointerId);
        seekFromEvent(e.clientX);
      }}
      onPointerMove={(e) => {
        if (e.buttons === 1) seekFromEvent(e.clientX);
      }}
    />
  );
}
