"use client";
// Tasks tab: live job list over WebSocket with polling fallback (3.4).
import { useEffect, useRef, useState } from "react";
import { getJSON, wsUrl, type JobDto } from "@/lib/api";

const STATUS_BADGE: Record<string, string> = {
  running: "ok",
  queued: "",
  succeeded: "ok",
  failed: "err",
};

function JobRow({ job }: { job: JobDto }) {
  const target = job.song_title
    ? `${job.song_artist ? job.song_artist + " — " : ""}${job.song_title}`
    : job.song_rel_path ?? "library";
  return (
    <div className="job">
      <div className="row spread">
        <span>
          <strong>{job.type}</strong> <span className="muted">· {target}</span>
        </span>
        <span className={`badge ${STATUS_BADGE[job.status] ?? ""}`}>{job.status}</span>
      </div>
      {(job.status === "running" || job.status === "queued") && (
        <div className="progress-track">
          <div className="progress-fill" style={{ width: `${job.progress * 100}%` }} />
        </div>
      )}
      {job.message && <div className="muted" style={{ marginTop: 6 }}>{job.message}</div>}
      {job.error && <div className="error" style={{ marginTop: 6 }}>{job.error}</div>}
    </div>
  );
}

export default function TasksPage() {
  const [jobs, setJobs] = useState<Map<number, JobDto>>(new Map());
  const [connected, setConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);

  useEffect(() => {
    let closed = false;
    let retry: ReturnType<typeof setTimeout>;

    function applyJobs(list: JobDto[], replace = false) {
      setJobs((prev) => {
        const next = replace ? new Map<number, JobDto>() : new Map(prev);
        for (const j of list) next.set(j.id, j);
        return next;
      });
    }

    function connect() {
      const ws = new WebSocket(wsUrl("/ws/jobs"));
      wsRef.current = ws;
      ws.onopen = () => setConnected(true);
      ws.onmessage = (ev) => {
        const msg = JSON.parse(ev.data);
        applyJobs(msg.jobs, msg.type === "snapshot");
      };
      ws.onclose = () => {
        setConnected(false);
        if (!closed) retry = setTimeout(connect, 3000);
      };
      ws.onerror = () => ws.close();
    }

    connect();
    // initial REST load in case the socket is slow to establish
    getJSON<{ jobs: JobDto[] }>("/api/jobs").then((d) => applyJobs(d.jobs)).catch(() => {});

    return () => {
      closed = true;
      clearTimeout(retry);
      wsRef.current?.close();
    };
  }, []);

  const all = [...jobs.values()];
  const active = all.filter((j) => j.status === "running" || j.status === "queued");
  const done = all
    .filter((j) => j.status !== "running" && j.status !== "queued")
    .sort((a, b) => b.updated_at - a.updated_at)
    .slice(0, 50);

  return (
    <div>
      <div className="row spread" style={{ marginBottom: 16 }}>
        <h2 style={{ margin: 0 }}>Tasks</h2>
        <span className={`badge ${connected ? "ok" : "err"}`}>
          {connected ? "live" : "reconnecting…"}
        </span>
      </div>

      {active.length === 0 && (
        <p className="muted">
          Nothing running or queued — the library is idle.{" "}
          <span className="mi">check_circle</span>
        </p>
      )}
      {active
        .sort((a, b) => (a.status === b.status ? a.id - b.id : a.status === "running" ? -1 : 1))
        .map((j) => (
          <JobRow key={j.id} job={j} />
        ))}

      {done.length > 0 && (
        <>
          <h3 className="muted" style={{ marginTop: 28 }}>Recent</h3>
          {done.map((j) => (
            <JobRow key={j.id} job={j} />
          ))}
        </>
      )}
    </div>
  );
}
