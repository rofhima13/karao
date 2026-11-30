"use client";
// Persisted settings screen (7.6): auto-scan, quality tier, detection.
import { useEffect, useState } from "react";
import { getJSON, sendJSON } from "@/lib/api";

type Settings = Record<string, string>;

export default function SettingsPage() {
  const [settings, setSettings] = useState<Settings | null>(null);
  const [status, setStatus] = useState<string | null>(null);

  useEffect(() => {
    getJSON<Settings>("/api/settings").then(setSettings).catch((e) => setStatus(String(e)));
  }, []);

  if (!settings) return <p className="muted">{status ?? "Loading…"}</p>;

  const set = (key: string, value: string) =>
    setSettings((s) => ({ ...s!, [key]: value }));

  async function save() {
    try {
      const saved = await sendJSON<Settings>("/api/settings", "PUT", settings);
      setSettings(saved);
      setStatus("Saved");
    } catch (e) {
      setStatus(String(e));
    }
    setTimeout(() => setStatus(null), 4000);
  }

  return (
    <div>
      <h2>Settings</h2>
      <div className="settings-form">
        <label className="check">
          <input
            type="checkbox"
            checked={settings.auto_scan_enabled === "true"}
            onChange={(e) => set("auto_scan_enabled", e.target.checked ? "true" : "false")}
          />
          Enable periodic auto-scan
        </label>

        <label>
          Auto-scan interval (minutes)
          <input
            type="number"
            min={1}
            value={settings.auto_scan_interval_minutes}
            onChange={(e) => set("auto_scan_interval_minutes", e.target.value)}
          />
        </label>

        <label>
          Streaming quality tier
          <select
            value={settings.quality_tier}
            onChange={(e) => set("quality_tier", e.target.value)}
          >
            <option value="original">Original (untouched)</option>
            <option value="high">High (~256 kbps AAC)</option>
            <option value="medium">Medium (~128 kbps AAC)</option>
            <option value="low">Low (~64 kbps AAC)</option>
          </select>
        </label>

        <label>
          Vocal-detection threshold (RMS ratio, lower = more songs treated as vocal)
          <input
            type="number"
            step="0.01"
            min="0"
            max="1"
            value={settings.vocal_threshold}
            onChange={(e) => set("vocal_threshold", e.target.value)}
          />
        </label>

        <label>
          Whisper model (lyric transcription/alignment)
          <select
            value={settings.whisper_model}
            onChange={(e) => set("whisper_model", e.target.value)}
          >
            <option value="large-v3">large-v3 (best, needs VRAM)</option>
            <option value="medium">medium</option>
            <option value="small">small</option>
            <option value="base">base (fastest)</option>
          </select>
        </label>

        <div className="row">
          <button className="primary" onClick={save}>
            Save
          </button>
          {status && <span className="muted">{status}</span>}
        </div>
      </div>
    </div>
  );
}
