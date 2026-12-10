import json
import uuid

import app.db as db
from app.ask.drafter import check_verbatim, draft
from app.ingest.parser import Cue
from app.llm.fake import FakeProvider


def _add_video_with_cues(texts):
    vid = str(uuid.uuid4())
    db.add_video(
        id=vid, original_file_name=f"{vid}.srt", title="Test",
        date="2026-01-01", guess_date=False, speakers=["Shabab"], fingerprint=vid,
    )
    cues = [Cue(idx=i, start_ms=i * 1000, end_ms=(i + 1) * 1000, speaker="Shabab", text=t)
            for i, t in enumerate(texts)]
    db.add_cues(vid, cues)
    return vid


def test_verbatim_check_flags_fabricated():
    draft_text = 'You should "definitely invest in SMSF" to build real wealth.'
    real_lines = ["Property is a great investment.", "SMSF can be powerful."]
    result = check_verbatim(draft_text, real_lines)
    assert not result["clean"]
    assert "definitely invest in SMSF" in result["flagged"]


def test_verbatim_check_passes_exact_quote():
    draft_text = 'He always says "Property is a great investment" in talks.'
    real_lines = ["Property is a great investment.", "SMSF can be powerful."]
    result = check_verbatim(draft_text, real_lines)
    assert result["clean"]
    assert result["flagged"] == []


def test_verbatim_check_no_quotes_is_clean():
    draft_text = "This draft has no quoted text in it at all."
    result = check_verbatim(draft_text, [])
    assert result["clean"]
    assert result["flagged"] == []


def test_draft_returns_draft_and_line_ids(tmp_db):
    _add_video_with_cues(["SMSF is powerful.", "Cash flow is key."])
    cue_rows = db.get_cues_by_ids([1, 2])
    retrieved = [dict(r) for r in cue_rows]

    provider = FakeProvider(responses=[{"draft": "SMSF builds wealth over time.", "line_ids": [1]}])
    result = draft("reel about SMSF", "reel", retrieved, provider=provider)

    assert result["ok"] is True
    assert result["draft"]
    assert isinstance(result["line_ids"], list)
    assert result["flagged"] == []


def test_draft_flags_fabricated_quote(tmp_db):
    _add_video_with_cues(["Property is a great asset."])
    cue_rows = db.get_cues_by_ids([1])
    retrieved = [dict(r) for r in cue_rows]

    # LLM puts a fabricated quote in the draft
    provider = FakeProvider(responses=[{
        "draft": 'As Shabab says: "Property will make you a millionaire overnight."',
        "line_ids": [1],
    }])
    result = draft("reel about property", "reel", retrieved, provider=provider)

    assert result["ok"] is True
    assert len(result["flagged"]) == 1
    assert "Property will make you a millionaire overnight" in result["flagged"][0]


def test_ask_history_stored(tmp_db):
    _add_video_with_cues(["SMSF is great for property investors."])
    cue_rows = db.get_cues_by_ids([1])
    retrieved = [dict(r) for r in cue_rows]

    provider = FakeProvider(responses=[{"draft": "SMSF is great.", "line_ids": [1]}])
    result = draft("SMSF reel", "reel", retrieved, provider=provider)

    answer_json = json.dumps({
        "draft": result.get("draft", ""),
        "line_ids": result.get("line_ids", []),
        "flagged": result.get("flagged", []),
        "mode": "reel",
    })
    db.upsert_history("ask", "SMSF reel", answer=answer_json)

    items = db.list_history("ask")
    assert len(items) == 1
    assert items[0]["query"] == "SMSF reel"
    parsed = json.loads(items[0]["answer"])
    assert parsed["mode"] == "reel"
    assert parsed["draft"]
