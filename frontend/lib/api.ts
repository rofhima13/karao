// The backend is exposed on its own port (8000); derive its URL from the page
// host so LAN access works, with NEXT_PUBLIC_API_BASE as an override.
export function apiBase(): string {
  if (typeof window === "undefined") return "http://localhost:8000";
  return (
    process.env.NEXT_PUBLIC_API_BASE ??
    `${window.location.protocol}//${window.location.hostname}:8000`
  );
}

export const api = (path: string) => `${apiBase()}${path}`;

export const wsUrl = (path: string) => api(path).replace(/^http/, "ws");

export async function getJSON<T>(path: string): Promise<T> {
  const res = await fetch(api(path));
  if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`);
  return res.json();
}

export async function sendJSON<T>(
  path: string,
  method: string,
  body?: unknown
): Promise<T> {
  const res = await fetch(api(path), {
    method,
    headers: { "content-type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (!res.ok) throw new Error(`${res.status}: ${await res.text()}`);
  return res.json();
}

export interface SongDto {
  id: number;
  relPath: string;
  title: string | null;
  artist: string | null;
  album: string | null;
  duration: number | null;
  ext: string;
  status: string;
  vocalStatus: string;
  vocalOverride: string | null;
  hasThumb: boolean;
  stemsReady: boolean;
  lyrics: { status: string; source: string | null; wordTimed: boolean } | null;
  midi: {
    hasMidi: boolean;
    hasScore: boolean;
    syncOffset: number;
    error: string | null;
  } | null;
}

export interface AlbumDto {
  album: string;
  artist: string | null;
  artistCount: number;
  count: number;
  thumbSongId: number | null;
}

export interface ArtistDto {
  artist: string;
  albumCount: number;
  count: number;
  thumbSongId: number | null;
}

export interface JobDto {
  id: number;
  type: string;
  kind: string;
  song_id: number | null;
  status: string;
  progress: number;
  message: string | null;
  error: string | null;
  created_at: number;
  updated_at: number;
  song_title: string | null;
  song_artist: string | null;
  song_rel_path: string | null;
}
