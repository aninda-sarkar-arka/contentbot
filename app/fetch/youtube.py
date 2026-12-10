"""YouTube caption and audio download via yt-dlp.

Requires: pip install yt-dlp
Optional transcription fallback: pip install faster-whisper
"""

import subprocess
import tempfile
from pathlib import Path


def _run_ytdlp(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["yt-dlp"] + args,
        capture_output=True,
        text=True,
        timeout=180,
    )


def download_captions(url: str, output_dir: Path) -> Path | None:
    """Try to download subtitles for a YouTube video.

    Tries manual subs first, then auto-generated. Returns the .srt/.vtt path or None.
    """
    _run_ytdlp([
        "--write-subs",
        "--write-auto-subs",
        "--sub-langs", "en,en-orig",
        "--sub-format", "vtt/srt/best",
        "--skip-download",
        "--no-playlist",
        "-o", str(output_dir / "%(title)s.%(ext)s"),
        url,
    ])
    # Prefer .srt over .vtt
    for ext in ("srt", "vtt"):
        for f in sorted(output_dir.glob(f"*.{ext}")):
            if f.stat().st_size > 100:
                return f
    return None


def download_audio(url: str, output_dir: Path) -> Path | None:
    """Download audio track as mp3 for transcription."""
    _run_ytdlp([
        "--extract-audio",
        "--audio-format", "mp3",
        "--audio-quality", "5",
        "--no-playlist",
        "-o", str(output_dir / "%(title)s.%(ext)s"),
        url,
    ])
    for ext in ("mp3", "m4a", "wav"):
        for f in sorted(output_dir.glob(f"*.{ext}")):
            if f.stat().st_size > 1000:
                return f
    return None


def get_title(url: str) -> str:
    """Return the video title without downloading it."""
    result = _run_ytdlp(["--get-title", "--no-playlist", url])
    return result.stdout.strip().splitlines()[0] if result.returncode == 0 else ""


def fetch_youtube(url: str, inbox_path: str) -> dict:
    """Download captions (or audio+transcription) from a YouTube URL.

    Places the resulting SRT in inbox_path and returns:
      {"ok": True, "file": str, "title": str, "method": "captions"|"transcription"}
    or {"ok": False, "error": str}.
    """
    inbox = Path(inbox_path)
    inbox.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)

        # Try captions first
        caption_file = download_captions(url, tmp_path)
        if caption_file:
            dest = inbox / caption_file.name
            dest.write_bytes(caption_file.read_bytes())
            title = caption_file.stem
            return {"ok": True, "file": str(dest), "title": title, "method": "captions"}

        # Fall back to audio transcription
        try:
            from app.fetch.transcriber import transcribe
        except ImportError:
            return {
                "ok": False,
                "error": "No captions found and faster-whisper is not installed. "
                         "Install it with: pip install faster-whisper",
            }

        audio_file = download_audio(url, tmp_path)
        if not audio_file:
            return {"ok": False, "error": "Could not download audio from this URL."}

        t_result = transcribe(audio_file, tmp_path)
        if not t_result["ok"]:
            return {"ok": False, "error": t_result["error"]}

        srt_file: Path = t_result["srt_file"]
        dest = inbox / srt_file.name
        dest.write_bytes(srt_file.read_bytes())
        return {
            "ok": True,
            "file": str(dest),
            "title": audio_file.stem,
            "method": "transcription",
        }
