"""Waveform peak precomputation (D7): JSON consumed by wavesurfer.js."""
import json
import subprocess
from pathlib import Path

import numpy as np

BUCKETS = 1600
SAMPLE_RATE = 8000  # decode rate for peak extraction; plenty for visuals


def peaks_from_array(samples: np.ndarray, duration: float, path: Path) -> None:
    """samples: float array, mono or (channels, n). Writes normalized peaks JSON."""
    if samples.ndim > 1:
        samples = samples.mean(axis=0)
    n = len(samples)
    if n == 0:
        data = [0.0] * BUCKETS
    else:
        edges = np.linspace(0, n, BUCKETS + 1, dtype=int)
        data = [
            float(np.abs(samples[edges[i]:edges[i + 1]]).max()) if edges[i + 1] > edges[i] else 0.0
            for i in range(BUCKETS)
        ]
        top = max(data) or 1.0
        data = [round(v / top, 4) for v in data]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"duration": duration, "peaks": data}))


def decode_mono(path: Path, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Decode any audio file to float32 mono via ffmpeg."""
    out = subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", str(sr),
         "-f", "f32le", "-"],
        capture_output=True, check=True, timeout=600,
    ).stdout
    return np.frombuffer(out, dtype=np.float32)


def compute_file_peaks(audio_path: Path, peaks_path: Path) -> None:
    samples = decode_mono(audio_path)
    duration = len(samples) / SAMPLE_RATE
    peaks_from_array(samples, duration, peaks_path)
