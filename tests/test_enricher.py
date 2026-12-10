import uuid

import app.db as db
from app.ingest.enricher import enrich_video
from app.ingest.parser import Cue
from app.llm.fake import FakeProvider
from app.llm.provider import LLMError, LLMProvider


def _add_video(cue_texts: list[str]) -> str:
    vid = str(uuid.uuid4())
    db.add_video(
        id=vid, original_file_name=f"{vid}.srt", title="untitled",
        date="2026-01-01", guess_date=False, speakers=[], fingerprint=vid,
    )
    cues = [
        Cue(idx=i, start_ms=i * 1000, end_ms=(i + 1) * 1000, speaker="", text=t)
        for i, t in enumerate(cue_texts)
    ]
    db.add_cues(vid, cues)
    return vid


def test_enrich_saves_title_and_summary(tmp_db):
    vid = _add_video(["hello world", "this is a test video"])
    p = FakeProvider(responses=[{"title": "My Great Video", "summary": "A great summary."}])
    result = enrich_video(vid, provider=p)

    assert result["ok"] is True
    assert result["title"] == "My Great Video"
    assert result["summary"] == "A great summary."

    row = db.get_video(vid)
    assert row["title"] == "My Great Video"
    assert row["summary"] == "A great summary."


def test_enrich_does_not_update_on_llm_failure(tmp_db):
    class FailProvider(LLMProvider):
        def _call(self, s, p):
            raise ValueError("bad")

    vid = _add_video(["hello world"])
    result = enrich_video(vid, provider=FailProvider())

    assert result["ok"] is False
    assert "error" in result
    assert db.get_video(vid)["title"] == "untitled"


def test_enrich_does_not_update_on_empty_title(tmp_db):
    vid = _add_video(["hello"])
    p = FakeProvider(responses=[{"title": "", "summary": "something"}])
    result = enrich_video(vid, provider=p)

    assert result["ok"] is False
    assert db.get_video(vid)["title"] == "untitled"


def test_enrich_applies_name_corrections(tmp_db):
    # Add a name correction to the DB
    with db.get_db() as conn:
        conn.execute("INSERT INTO names (heard, correct_name) VALUES (?, ?)", ("Lodge", "Loch"))

    vid = _add_video(["hello world"])
    p = FakeProvider(responses=[{"title": "Lodge Property Strategy", "summary": "Lodge buys property."}])
    result = enrich_video(vid, provider=p)

    assert result["ok"] is True
    assert "Loch" in result["title"]
    assert "Loch" in result["summary"]
