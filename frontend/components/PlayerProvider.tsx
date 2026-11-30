"use client";
// Persistent, app-wide playback engine. Owns a play queue plus three preloaded
// <audio> elements (original/instrumental/acapella) for the active song; only
// the selected stem is audible. A single rAF clock reads the active element's
// currentTime so every waveform in the app can render from one source of truth.
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { api, type SongDto } from "@/lib/api";

export type Stem = "original" | "instrumental" | "acapella";
export type Repeat = "off" | "all" | "one";
const STEMS: Stem[] = ["original", "instrumental", "acapella"];

interface PlayerState {
  queue: SongDto[];
  current: SongDto | null;
  stem: Stem;
  time: number;
  duration: number;
  playing: boolean;
  repeat: Repeat;
  shuffle: boolean;
}

interface PlayerApi extends PlayerState {
  /** Load `songs` as the queue and start at `index`; `stem` defaults to original. */
  loadQueue: (songs: SongDto[], index: number, stem?: Stem) => void;
  toggle: () => void;
  play: () => void;
  pause: () => void;
  /** Seek the active song to an absolute time in seconds. */
  seek: (seconds: number) => void;
  next: () => void;
  prev: () => void;
  setStem: (stem: Stem) => void;
  cycleRepeat: () => void;
  toggleShuffle: () => void;
}

const PlayerCtx = createContext<PlayerApi | null>(null);

function stemAvailable(song: SongDto | null, stem: Stem): boolean {
  return !!song && (stem === "original" || song.stemsReady);
}

/** Shuffle indices 0..n-1, placing `keep` first so the current track continues. */
function shuffledOrder(n: number, keep: number): number[] {
  const rest = [];
  for (let i = 0; i < n; i++) if (i !== keep) rest.push(i);
  for (let i = rest.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [rest[i], rest[j]] = [rest[j], rest[i]];
  }
  return keep >= 0 ? [keep, ...rest] : rest;
}

export function PlayerProvider({ children }: { children: ReactNode }) {
  const els = useRef<Record<Stem, HTMLAudioElement | null>>({
    original: null,
    instrumental: null,
    acapella: null,
  });

  const [state, setState] = useState<PlayerState>({
    queue: [],
    current: null,
    stem: "original",
    time: 0,
    duration: 0,
    playing: false,
    repeat: "off",
    shuffle: false,
  });

  // Engine-authoritative refs, read synchronously by imperative handlers so the
  // seamless stem switch and queue advancement don't chase async React state.
  const stemRef = useRef<Stem>("original");
  const queueRef = useRef<SongDto[]>([]);
  const orderRef = useRef<number[]>([]); // effective play order (queue indices)
  const posRef = useRef(0); // position within orderRef
  const repeatRef = useRef<Repeat>("off");
  const playingRef = useRef(false);

  const activeEl = () => els.current[stemRef.current];

  // Point the three elements at the active song's stems and cue/optionally play.
  const applyCurrent = useCallback((song: SongDto, stem: Stem, autoplay: boolean) => {
    const useStem = stemAvailable(song, stem) ? stem : "original";
    stemRef.current = useStem;
    for (const st of STEMS) {
      const el = els.current[st];
      if (!el) continue;
      if (stemAvailable(song, st)) {
        const url = api(`/api/songs/${song.id}/audio/${st}`);
        if (el.src !== url) el.src = url;
      } else {
        el.removeAttribute("src");
        el.load();
      }
      el.muted = st !== useStem;
      el.currentTime = 0;
    }
    playingRef.current = autoplay;
    setState((s) => ({
      ...s,
      current: song,
      stem: useStem,
      time: 0,
      duration: song.duration ?? 0,
      playing: autoplay,
    }));
    if (autoplay) activeEl()?.play().catch(() => {});
  }, []);

  const loadIndex = useCallback(
    (pos: number, stem: Stem, autoplay: boolean) => {
      const order = orderRef.current;
      if (pos < 0 || pos >= order.length) return;
      posRef.current = pos;
      applyCurrent(queueRef.current[order[pos]], stem, autoplay);
    },
    [applyCurrent],
  );

  const loadQueue = useCallback(
    (songs: SongDto[], index: number, stem: Stem = "original") => {
      if (!songs.length) return;
      queueRef.current = songs;
      const shuffle = state.shuffle;
      orderRef.current = shuffle
        ? shuffledOrder(songs.length, index)
        : songs.map((_, i) => i);
      const pos = shuffle ? 0 : index;
      setState((s) => ({ ...s, queue: songs }));
      loadIndex(pos, stem, true);
    },
    [state.shuffle, loadIndex],
  );

  const play = useCallback(() => {
    if (!queueRef.current.length) return;
    playingRef.current = true;
    setState((s) => ({ ...s, playing: true }));
    activeEl()?.play().catch(() => {});
  }, []);

  const pause = useCallback(() => {
    playingRef.current = false;
    setState((s) => ({ ...s, playing: false }));
    STEMS.forEach((st) => els.current[st]?.pause());
  }, []);

  const toggle = useCallback(() => {
    if (playingRef.current) pause();
    else play();
  }, [play, pause]);

  const seek = useCallback((seconds: number) => {
    const el = activeEl();
    if (!el) return;
    const t = Math.max(0, seconds);
    STEMS.forEach((st) => {
      const e = els.current[st];
      if (e) e.currentTime = t;
    });
    setState((s) => ({ ...s, time: t }));
  }, []);

  const advance = useCallback(
    (dir: 1 | -1, auto = false) => {
      const order = orderRef.current;
      if (!order.length) return;
      let pos = posRef.current + dir;
      if (pos >= order.length) {
        if (repeatRef.current === "all") pos = 0;
        else return pause();
      } else if (pos < 0) {
        pos = repeatRef.current === "all" ? order.length - 1 : 0;
      }
      loadIndex(pos, stemRef.current, auto || playingRef.current);
    },
    [loadIndex, pause],
  );

  const next = useCallback(() => advance(1), [advance]);
  const prev = useCallback(() => {
    // Mirror common players: restart the track if we're past the intro.
    const el = activeEl();
    if (el && el.currentTime > 3) return seek(0);
    advance(-1);
  }, [advance, seek]);

  // Seamless stem switch: snap the target element to the live position, then
  // hand over audibility/playback within the same tick, preserving play state.
  const setStem = useCallback((target: Stem) => {
    const from = stemRef.current;
    if (target === from) return;
    if (!stemAvailable(queueRef.current[orderRef.current[posRef.current]] ?? null, target)) return;
    const fromEl = els.current[from];
    const toEl = els.current[target];
    if (!toEl) return;
    const at = fromEl ? fromEl.currentTime : 0;
    toEl.currentTime = at;
    toEl.muted = false;
    if (fromEl) fromEl.muted = true;
    if (playingRef.current) {
      toEl.play().catch(() => {});
      fromEl?.pause();
    }
    stemRef.current = target;
    setState((s) => ({ ...s, stem: target }));
  }, []);

  const cycleRepeat = useCallback(() => {
    const nextMode: Repeat =
      repeatRef.current === "off" ? "all" : repeatRef.current === "all" ? "one" : "off";
    repeatRef.current = nextMode;
    setState((s) => ({ ...s, repeat: nextMode }));
  }, []);

  const toggleShuffle = useCallback(() => {
    setState((s) => {
      const on = !s.shuffle;
      const cur = posRef.current;
      const curIndex = orderRef.current[cur] ?? 0;
      orderRef.current = on
        ? shuffledOrder(queueRef.current.length, curIndex)
        : queueRef.current.map((_, i) => i);
      posRef.current = on ? 0 : curIndex;
      return { ...s, shuffle: on };
    });
  }, []);

  // Single rAF clock: mirror the authoritative element's time/duration to state.
  useEffect(() => {
    let raf = 0;
    const tick = () => {
      const el = activeEl();
      if (el) {
        setState((s) => {
          const time = el.currentTime;
          const duration = Number.isFinite(el.duration) && el.duration > 0
            ? el.duration
            : s.duration;
          if (time === s.time && duration === s.duration) return s;
          return { ...s, time, duration };
        });
      }
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, []);

  const onEnded = useCallback(() => {
    if (repeatRef.current === "one") {
      seek(0);
      play();
    } else {
      advance(1, true);
    }
  }, [advance, play, seek]);

  const value: PlayerApi = {
    ...state,
    loadQueue,
    toggle,
    play,
    pause,
    seek,
    next,
    prev,
    setStem,
    cycleRepeat,
    toggleShuffle,
  };

  return (
    <PlayerCtx.Provider value={value}>
      {children}
      {/* Hidden engine elements: only the active, unmuted one is audible. */}
      <div style={{ display: "none" }} aria-hidden>
        {STEMS.map((st) => (
          <audio
            key={st}
            ref={(el) => {
              els.current[st] = el;
            }}
            preload="auto"
            onEnded={onEnded}
          />
        ))}
      </div>
    </PlayerCtx.Provider>
  );
}

export function usePlayer(): PlayerApi {
  const ctx = useContext(PlayerCtx);
  if (!ctx) throw new Error("usePlayer must be used within a PlayerProvider");
  return ctx;
}
