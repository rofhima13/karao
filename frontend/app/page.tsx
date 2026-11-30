"use client";
// Library browser: searchable Songs / Albums / Artists views plus the retained
// on-disk Folders browse. All playback flows through the global player.
import Link from "next/link";
import { Suspense, useCallback, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import {
  api,
  getJSON,
  sendJSON,
  type AlbumDto,
  type ArtistDto,
  type SongDto,
} from "@/lib/api";
import SongCard from "@/components/SongCard";
import { usePlayer } from "@/components/PlayerProvider";

type View = "songs" | "albums" | "artists" | "folders";
const VIEWS: { id: View; label: string }[] = [
  { id: "songs", label: "Songs" },
  { id: "albums", label: "Albums" },
  { id: "artists", label: "Artists" },
  { id: "folders", label: "Folders" },
];

// ---------------------------------------------------------------- Songs view

function SongsView({ search, sort }: { search: string; sort: string }) {
  const [songs, setSongs] = useState<SongDto[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const q = new URLSearchParams({ search, sort }).toString();
    getJSON<{ songs: SongDto[] }>(`/api/tracks?${q}`)
      .then((d) => {
        setSongs(d.songs);
        setError(null);
      })
      .catch((e) => setError(String(e)));
  }, [search, sort]);

  if (error) return <p className="error">Backend unreachable: {error}</p>;
  if (!songs) return <p className="muted">Loading…</p>;
  if (!songs.length) return <p className="muted">No songs match.</p>;
  return (
    <>
      {songs.map((s, i) => (
        <SongCard key={s.id} song={s} queue={songs} index={i} />
      ))}
    </>
  );
}

// ------------------------------------------------------- Albums / Artists

function CoverTile({ thumbSongId }: { thumbSongId: number | null }) {
  const [failed, setFailed] = useState(false);
  if (thumbSongId && !failed) {
    // eslint-disable-next-line @next/next/no-img-element
    return (
      <img
        className="tile-cover"
        src={api(`/api/songs/${thumbSongId}/thumb`)}
        alt=""
        onError={() => setFailed(true)}
      />
    );
  }
  return (
    <div className="tile-cover placeholder">
      <span className="mi">album</span>
    </div>
  );
}

// Drill-in list of the tracks in a chosen album/artist.
function GroupTracks({
  kind,
  value,
  title,
  onBack,
}: {
  kind: "albums" | "artists";
  value: string;
  title: string;
  onBack: () => void;
}) {
  const player = usePlayer();
  const [songs, setSongs] = useState<SongDto[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const key = kind === "albums" ? "album" : "artist";
    const sort = kind === "albums" ? "title" : "album";
    const q = new URLSearchParams({ [key]: value, sort }).toString();
    getJSON<{ songs: SongDto[] }>(`/api/tracks?${q}`)
      .then((d) => {
        setSongs(d.songs);
        setError(null);
      })
      .catch((e) => setError(String(e)));
  }, [kind, value]);

  return (
    <div>
      <div className="row spread" style={{ marginBottom: 16 }}>
        <div className="row" style={{ gap: 10 }}>
          <button onClick={onBack}>
            <span className="mi">arrow_back</span> Back
          </button>
          <h2 style={{ margin: 0, fontSize: 20 }}>{title}</h2>
        </div>
        {songs && songs.length > 0 && (
          <button className="primary" onClick={() => player.loadQueue(songs, 0, "original")}>
            <span className="mi">play_arrow</span> Play all
          </button>
        )}
      </div>
      {error && <p className="error">Backend unreachable: {error}</p>}
      {!songs && !error && <p className="muted">Loading…</p>}
      {songs?.map((s, i) => (
        <SongCard key={s.id} song={s} queue={songs} index={i} />
      ))}
      {songs && !songs.length && <p className="muted">No tracks.</p>}
    </div>
  );
}

function GroupView({ kind, search }: { kind: "albums" | "artists"; search: string }) {
  const [rows, setRows] = useState<(AlbumDto | ArtistDto)[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selected, setSelected] = useState<{ value: string; title: string } | null>(null);

  useEffect(() => {
    const q = new URLSearchParams({ search }).toString();
    getJSON<{ albums?: AlbumDto[]; artists?: ArtistDto[] }>(`/api/${kind}?${q}`)
      .then((d) => {
        setRows((d.albums ?? d.artists ?? []) as (AlbumDto | ArtistDto)[]);
        setError(null);
      })
      .catch((e) => setError(String(e)));
  }, [kind, search]);

  // Leaving a drill-in when the tab/search changes underneath us.
  useEffect(() => {
    setSelected(null);
  }, [kind]);

  if (selected) {
    return (
      <GroupTracks
        kind={kind}
        value={selected.value}
        title={selected.title}
        onBack={() => setSelected(null)}
      />
    );
  }

  if (error) return <p className="error">Backend unreachable: {error}</p>;
  if (!rows) return <p className="muted">Loading…</p>;
  if (!rows.length) return <p className="muted">No {kind} match.</p>;

  return (
    <div className="tile-grid">
      {rows.map((row) => {
        const isAlbum = kind === "albums";
        const title = isAlbum ? (row as AlbumDto).album : (row as ArtistDto).artist;
        const sub = isAlbum
          ? (row as AlbumDto).artistCount > 1
            ? "Various artists"
            : (row as AlbumDto).artist ?? "Unknown artist"
          : `${(row as ArtistDto).albumCount} album${(row as ArtistDto).albumCount === 1 ? "" : "s"}`;
        return (
          <button
            key={title}
            className="tile"
            onClick={() => setSelected({ value: title, title })}
          >
            <CoverTile thumbSongId={row.thumbSongId} />
            <div className="tile-title">{title}</div>
            <div className="tile-sub">
              {sub} · {row.count} track{row.count === 1 ? "" : "s"}
            </div>
          </button>
        );
      })}
    </div>
  );
}

// --------------------------------------------------------------- Folders view

interface LibraryResponse {
  path: string;
  folders: string[];
  songs: SongDto[];
}

function FoldersView() {
  const params = useSearchParams();
  const path = params.get("path") ?? "";
  const [data, setData] = useState<LibraryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      setData(await getJSON<LibraryResponse>(`/api/library?path=${encodeURIComponent(path)}`));
      setError(null);
    } catch (e) {
      setError(String(e));
    }
  }, [path]);

  useEffect(() => {
    load();
  }, [load]);

  const crumbs = path ? path.split("/") : [];

  return (
    <div>
      <div className="breadcrumbs">
        <Link href="/?view=folders">Library</Link>
        {crumbs.map((part, i) => (
          <span key={i}>
            {" / "}
            <Link href={`/?view=folders&path=${encodeURIComponent(crumbs.slice(0, i + 1).join("/"))}`}>
              {part}
            </Link>
          </span>
        ))}
      </div>

      {error && <p className="error">Backend unreachable: {error}</p>}
      {!data && !error && <p className="muted">Loading…</p>}

      {data && (
        <>
          {data.folders.length > 0 && (
            <div className="folder-grid">
              {data.folders.map((f) => (
                <Link
                  key={f}
                  className="folder"
                  href={`/?view=folders&path=${encodeURIComponent(path ? `${path}/${f}` : f)}`}
                >
                  <span className="mi">folder</span> {f}
                </Link>
              ))}
            </div>
          )}
          {data.songs.map((s, i) => (
            <SongCard key={s.id} song={s} queue={data.songs} index={i} />
          ))}
          {data.folders.length === 0 && data.songs.length === 0 && (
            <p className="muted">
              Nothing here yet. Mount your music into the input directory and hit “Scan
              now”.
            </p>
          )}
        </>
      )}
    </div>
  );
}

// --------------------------------------------------------------------- shell

function LibraryShell() {
  const params = useSearchParams();
  const [view, setView] = useState<View>((params.get("view") as View) ?? "songs");
  const [search, setSearch] = useState("");
  const [sort, setSort] = useState("title");
  const [scanMsg, setScanMsg] = useState<string | null>(null);

  async function scanNow() {
    try {
      await sendJSON(`/api/scan`, "POST");
      setScanMsg("Scan enqueued — follow progress in the Tasks tab.");
      setTimeout(() => setScanMsg(null), 5000);
    } catch (e) {
      setScanMsg(String(e));
    }
  }

  return (
    <div>
      <div className="row spread" style={{ marginBottom: 16, flexWrap: "wrap", gap: 12 }}>
        <div className="tabs">
          {VIEWS.map((v) => (
            <button
              key={v.id}
              className={view === v.id ? "active" : ""}
              onClick={() => setView(v.id)}
            >
              {v.label}
            </button>
          ))}
        </div>
        <div className="row">
          {scanMsg && <span className="muted">{scanMsg}</span>}
          <button className="primary" onClick={scanNow}>
            Scan now
          </button>
        </div>
      </div>

      {view !== "folders" && (
        <div className="row" style={{ marginBottom: 16, gap: 10 }}>
          <input
            type="search"
            placeholder="Search title, artist, album…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            style={{ flex: 1 }}
          />
          {view === "songs" && (
            <select value={sort} onChange={(e) => setSort(e.target.value)}>
              <option value="title">Title</option>
              <option value="artist">Artist</option>
              <option value="album">Album</option>
              <option value="duration">Duration</option>
              <option value="recent">Recently added</option>
            </select>
          )}
        </div>
      )}

      {view === "songs" && <SongsView search={search} sort={sort} />}
      {view === "albums" && <GroupView kind="albums" search={search} />}
      {view === "artists" && <GroupView kind="artists" search={search} />}
      {view === "folders" && <FoldersView />}
    </div>
  );
}

export default function LibraryPage() {
  return (
    <Suspense>
      <LibraryShell />
    </Suspense>
  );
}
