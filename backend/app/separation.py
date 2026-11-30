"""Demucs separation job: htdemucs stems -> acapella/instrumental (D4, D5).

- acapella  = vocals stem
- instrumental = drums + bass + other
- vocal-energy gate decides "no vocals / instrumental" (threshold setting)
- outputs transcoded to the source codec with metadata/cover art copied
- waveform peaks precomputed for original + both stems
"""
import logging
import subprocess
import tempfile
import wave
from pathlib import Path

import numpy as np

from . import dao, gpu, jobqueue, paths, peaks

log = logging.getLogger("karao.separation")

_model = None
_model_name = None


def _get_model(name: str):
    global _model, _model_name
    from demucs.pretrained import get_model
    if _model is None or _model_name != name:
        model = get_model(name)
        model.to(gpu.device())
        model.eval()
        _model, _model_name = model, name
    return _model


def _separate_file(model, source, progress):
    """Run demucs over the file; returns (origin, {stem_name: tensor}, sr)."""
    import torch
    from demucs.apply import apply_model
    from demucs.audio import AudioFile
    wav = AudioFile(source).read(
        streams=0, samplerate=model.samplerate, channels=model.audio_channels
    )
    ref = wav.mean(0)
    std = ref.std() + 1e-8
    normalized = (wav - ref.mean()) / std
    progress(0.15, "separating stems")
    with torch.no_grad():
        sources = apply_model(
            model, normalized[None], device=gpu.device(), split=True, overlap=0.25
        )[0]
    sources = sources * std + ref.mean()
    return wav, dict(zip(model.sources, sources)), model.samplerate


def _write_wav(path: Path, tensor, sr: int) -> None:
    """16-bit PCM WAV from a (channels, samples) tensor (demucs' default depth)."""
    arr = tensor.detach().cpu().numpy().T
    arr = np.clip(arr, -1.0, 1.0)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(arr.shape[1])
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((arr * 32767).astype("<i2").tobytes())


def _rms(t) -> float:
    arr = t.detach().cpu().numpy() if hasattr(t, "detach") else np.asarray(t)
    return float(np.sqrt(np.mean(np.square(arr), dtype=np.float64)) + 1e-12)


def _codec_args(ext: str, source_codec: str | None) -> list[str]:
    ext = ext.lower()
    if ext == ".mp3":
        return ["-c:a", "libmp3lame", "-q:a", "0", "-id3v2_version", "3"]
    if ext == ".flac":
        return ["-c:a", "flac"]
    if ext in (".m4a", ".aac"):
        if source_codec == "alac":
            return ["-c:a", "alac"]
        return ["-c:a", "aac", "-b:a", "256k"]
    if ext == ".ogg":
        return ["-c:a", "libvorbis", "-q:a", "7"]
    if ext == ".opus":
        return ["-c:a", "libopus", "-b:a", "192k"]
    if ext in (".wav", ".aif", ".aiff"):
        codec = source_codec if source_codec and source_codec.startswith("pcm_") else "pcm_s16le"
        return ["-c:a", codec]
    if ext == ".wma":
        return ["-c:a", "wmav2", "-b:a", "256k"]
    return ["-c:a", "aac", "-b:a", "256k"]


def _transcode(wav: Path, source: Path, dest: Path, source_codec: str | None) -> None:
    """Format-match the stem to the source codec, copying metadata + cover art."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    base = ["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-i", str(source)]
    codec = _codec_args(dest.suffix, source_codec)
    with_art = base + ["-map", "0:a", "-map", "1:v?", "-map_metadata", "1",
                       "-c:v", "copy", "-disposition:v:0", "attached_pic",
                       *codec, str(dest)]
    without_art = base + ["-map", "0:a", "-map_metadata", "1", *codec, str(dest)]
    try:
        subprocess.run(with_art, capture_output=True, check=True, timeout=1800)
    except subprocess.CalledProcessError:
        subprocess.run(without_art, capture_output=True, check=True, timeout=1800)


def run_separation(job: dict, progress) -> str:
    song = dao.get_song(job["song_id"])
    if song is None:
        raise RuntimeError(f"song {job['song_id']} not found")
    source = paths.source_path(song["rel_path"])
    if not source.exists():
        dao.update_song(song["id"], status="missing")
        raise RuntimeError(f"source file missing: {song['rel_path']}")

    override = song.get("vocal_override")
    if override == "force_instrumental":
        dao.update_song(song["id"], vocal_status="no_vocals",
                        vocal_source="override", status="processed")
        return "skipped: manually marked instrumental"

    if dao.stems_current(song):
        return "skipped: stems already current"

    settings = dao.get_settings()
    threshold = float(settings.get("vocal_threshold", "0.08"))
    model = settings.get("demucs_model", "htdemucs")

    progress(0.02, f"loading {model} on {gpu.device()}")
    demucs_model = _get_model(model)
    origin, stems, sr = _separate_file(demucs_model, source, progress)

    vocals = stems["vocals"]
    instrumental = stems["drums"] + stems["bass"] + stems["other"]

    art = paths.artifacts(song["rel_path"], song["ext"])
    duration = origin.shape[-1] / sr

    # Waveform peaks for the original come free from the decoded mix.
    progress(0.68, "computing waveform peaks")
    peaks.peaks_from_array(origin.cpu().numpy(), duration, art["peaks_original"])

    # Vocal-energy gate (D5): below-threshold vocals => instrumental song.
    ratio = _rms(vocals) / _rms(origin)
    dao.update_song(song["id"], vocal_ratio=ratio)
    if ratio < threshold and override != "force_vocals":
        dao.update_song(song["id"], vocal_status="no_vocals",
                        vocal_source="energy", status="processed")
        return f"no vocals detected (ratio {ratio:.3f} < {threshold}); stems withheld"

    progress(0.72, "encoding stems")
    with tempfile.TemporaryDirectory() as tmp:
        tmpdir = Path(tmp)
        acapella_wav = tmpdir / "acapella.wav"
        instrumental_wav = tmpdir / "instrumental.wav"
        _write_wav(acapella_wav, vocals, sr)
        _write_wav(instrumental_wav, instrumental, sr)
        _transcode(instrumental_wav, source, art["instrumental"], song["codec"])
        progress(0.82, "encoding stems")
        _transcode(acapella_wav, source, art["acapella"], song["codec"])

    progress(0.9, "computing stem peaks")
    peaks.peaks_from_array(vocals.cpu().numpy(), duration, art["peaks_acapella"])
    peaks.peaks_from_array(instrumental.cpu().numpy(), duration, art["peaks_instrumental"])

    sig = song["content_sig"]
    dao.record_stem(song["id"], "instrumental", paths.to_output_rel(art["instrumental"]), sig)
    dao.record_stem(song["id"], "acapella", paths.to_output_rel(art["acapella"]), sig)
    dao.update_song(song["id"], vocal_status="vocals",
                    vocal_source="override" if override == "force_vocals" else "energy",
                    status="processed")

    # Chain lyric acquisition/alignment now that the vocal stem exists.
    jobqueue.enqueue("lyrics", kind="gpu", song_id=song["id"])
    return f"stems generated (vocal ratio {ratio:.3f})"
