"""Audio transcription using faster-whisper (optional soft dependency).

Install: pip install faster-whisper
Default model: tiny (runs on CPU with 8 GB RAM, ~300 MB).
Set CB_WHISPER_MODEL env var to use a larger model (base, small, medium).
"""

import os
from pathlib import Path


def _ms_to_srt_time(ms: int) -> str:
    h, rem = divmod(ms // 1000, 3600)
    m, s = divmod(rem, 60)
    frac = ms % 1000
    return f"{h:02d}:{m:02d}:{s:02d},{frac:03d}"


def transcribe(audio_path: Path, output_dir: Path) -> dict:
    """Transcribe an audio file to SRT using faster-whisper.

    Returns {"ok": bool, "srt_file": Path} or {"ok": False, "error": str}.
    """
    try:
        from faster_whisper import WhisperModel  # type: ignore
    except ImportError:
        return {
            "ok": False,
            "error": (
                "faster-whisper is not installed. "
                "No captions were found and audio transcription is unavailable. "
                "Install with: pip install faster-whisper"
            ),
        }

    model_size = os.environ.get("CB_WHISPER_MODEL", "tiny")
    model = WhisperModel(model_size, device="cpu", compute_type="int8")

    try:
        segments, _info = model.transcribe(str(audio_path), language="en")
    except Exception as e:
        return {"ok": False, "error": f"Transcription failed: {e}"}

    srt_path = output_dir / (audio_path.stem + ".srt")
    with open(srt_path, "w", encoding="utf-8") as f:
        for i, seg in enumerate(segments, 1):
            start = _ms_to_srt_time(int(seg.start * 1000))
            end = _ms_to_srt_time(int(seg.end * 1000))
            f.write(f"{i}\n{start} --> {end}\n{seg.text.strip()}\n\n")

    return {"ok": True, "srt_file": srt_path}
