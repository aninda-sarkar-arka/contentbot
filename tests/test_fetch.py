"""Tests for app/fetch/ - mock yt-dlp subprocess so no network is needed."""

import subprocess
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest


FAKE_SRT = "1\n00:00:01,000 --> 00:00:03,000\nHello world.\n\n2\n00:00:04,000 --> 00:00:06,000\nThis is a test.\n\n"
FAKE_VTT = "WEBVTT\n\n00:00:01.000 --> 00:00:03.000\nHello world.\n\n00:00:04.000 --> 00:00:06.000\nThis is a test.\n\n"


def _mock_ytdlp_captions(output_dir: Path, filename: str = "My Video.en.srt", content: str = FAKE_SRT):
    """Side-effect: create a fake subtitle file and return a mock CompletedProcess."""
    (output_dir / filename).write_text(content, encoding="utf-8")
    return MagicMock(returncode=0, stdout="", stderr="")


def test_download_captions_returns_path(tmp_path):
    from app.fetch.youtube import download_captions

    def fake_run(cmd, **kwargs):
        # Identify the output dir from -o argument
        idx = cmd.index("-o")
        out_template = cmd[idx + 1]
        out_dir = Path(out_template).parent
        (out_dir / "My Video.en.srt").write_text(FAKE_SRT, encoding="utf-8")
        return MagicMock(returncode=0, stdout="", stderr="")

    with patch("app.fetch.youtube.subprocess.run", side_effect=fake_run):
        result = download_captions("https://youtube.com/watch?v=test", tmp_path)

    assert result is not None
    assert result.suffix == ".srt"


def test_download_captions_returns_none_when_no_files(tmp_path):
    from app.fetch.youtube import download_captions

    with patch("app.fetch.youtube.subprocess.run", return_value=MagicMock(returncode=0)):
        result = download_captions("https://youtube.com/watch?v=test", tmp_path)

    assert result is None


def test_fetch_youtube_captions_copies_to_inbox(tmp_path):
    from app.fetch.youtube import fetch_youtube

    inbox = tmp_path / "inbox"
    inbox.mkdir()
    work = tmp_path / "work"
    work.mkdir()

    def fake_run(cmd, **kwargs):
        idx = cmd.index("-o")
        out_dir = Path(cmd[idx + 1]).parent
        (out_dir / "My Video.en.srt").write_text(FAKE_SRT, encoding="utf-8")
        return MagicMock(returncode=0, stdout="", stderr="")

    with patch("app.fetch.youtube.subprocess.run", side_effect=fake_run):
        result = fetch_youtube("https://youtube.com/watch?v=test", str(inbox))

    assert result["ok"] is True
    assert result["method"] == "captions"
    assert Path(result["file"]).exists()
    assert Path(result["file"]).read_text(encoding="utf-8") == FAKE_SRT


def test_fetch_youtube_no_captions_no_audio_returns_error(tmp_path):
    """When yt-dlp downloads nothing at all, fetch_youtube returns an error."""
    inbox = tmp_path / "inbox"
    inbox.mkdir()

    # subprocess.run succeeds but creates no files
    with patch("app.fetch.youtube.subprocess.run", return_value=MagicMock(returncode=0, stdout="", stderr="")):
        from app.fetch.youtube import fetch_youtube
        result = fetch_youtube("https://youtube.com/watch?v=unavailable", str(inbox))

    assert not result["ok"]
    assert result["error"]


def test_transcriber_returns_error_without_faster_whisper(tmp_path):
    """transcribe() returns ok=False and a helpful message when faster-whisper is missing."""
    import sys
    with patch.dict(sys.modules, {"faster_whisper": None}):
        from app.fetch import transcriber
        import importlib
        importlib.reload(transcriber)
        result = transcriber.transcribe(tmp_path / "audio.mp3", tmp_path)

    assert not result["ok"]
    assert "faster-whisper" in result["error"].lower()


def test_fetch_import_pipeline(tmp_db, tmp_path):
    """Full pipeline: fetch_youtube -> import_content lands in DB."""
    from app.fetch.youtube import fetch_youtube
    from app.ingest.importer import import_content

    inbox = tmp_path / "inbox"
    inbox.mkdir()

    def fake_run(cmd, **kwargs):
        idx = cmd.index("-o")
        out_dir = Path(cmd[idx + 1]).parent
        (out_dir / "Interview 2026-01-15.en.srt").write_text(FAKE_SRT, encoding="utf-8")
        return MagicMock(returncode=0, stdout="", stderr="")

    with patch("app.fetch.youtube.subprocess.run", side_effect=fake_run):
        fetch_result = fetch_youtube("https://youtube.com/watch?v=test", str(inbox))

    assert fetch_result["ok"]

    srt_text = Path(fetch_result["file"]).read_text(encoding="utf-8")
    imp = import_content(Path(fetch_result["file"]).name, srt_text)
    assert imp["status"] == "added"
    assert imp["msg"].startswith("added")
