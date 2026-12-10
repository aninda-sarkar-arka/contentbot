import uuid

import app.db as db
from app.ingest.parser import Cue
from app.knowledge.sorter import sort_video
from app.llm.fake import FakeProvider
from app.llm.provider import LLMError, LLMProvider


def _add_video(cue_texts: list[str]) -> str:
    vid = str(uuid.uuid4())
    db.add_video(
        id=vid, original_file_name=f"{vid}.srt", title="test",
        date="2026-01-01", guess_date=False, speakers=[], fingerprint=vid,
    )
    cues = [
        Cue(idx=i, start_ms=i * 1000, end_ms=(i + 1) * 1000, speaker="", text=t)
        for i, t in enumerate(cue_texts)
    ]
    db.add_cues(vid, cues)
    return vid


def test_sort_creates_topics(tmp_db):
    vid = _add_video(["Start with the goal.", "Cash flow first.", "Strategy matters."])
    p = FakeProvider(responses=[{
        "passages": [{"topic": "Strategy and portfolio", "from": 1, "to": 3}],
        "notes": [{"topic": "Strategy and portfolio", "from": 1, "to": 3,
                   "point": "Start with goal before buying.", "kind": "advice"}],
        "qa": [],
    }])
    result = sort_video(vid, provider=p)

    assert result["ok"] is True
    assert "Strategy and portfolio" in result["topics"]
    topics = db.get_topics()
    names = [t["name"] for t in topics]
    assert "Strategy and portfolio" in names


def test_sort_detects_qa(tmp_db):
    vid = _add_video([
        "Hello everyone.",       # 1
        "What about SMSF?",      # 2
        "Great question.",        # 3
        "SMSF is a strategy.",   # 4
        "Thank you.",            # 5
    ])
    p = FakeProvider(responses=[{
        "passages": [{"topic": "SMSF", "from": 2, "to": 5}],
        "notes": [],
        "qa": [{"qFrom": 2, "qTo": 2, "aFrom": 3, "aTo": 4, "asker": ""}],
    }])
    result = sort_video(vid, provider=p)

    assert result["ok"] is True
    assert result["qa_count"] == 1


def test_sort_ignores_out_of_range_lines(tmp_db):
    vid = _add_video(["hello", "world"])
    p = FakeProvider(responses=[{
        "passages": [
            {"topic": "Skip", "from": 1, "to": 2},
            {"topic": "SMSF", "from": 999, "to": 1000},
        ],
        "notes": [],
        "qa": [],
    }])
    result = sort_video(vid, provider=p)

    assert result["ok"] is True
    assert "SMSF" not in result["topics"]


def test_sort_clears_previous_on_resort(tmp_db):
    vid = _add_video(["hello", "world", "foo"])
    p1 = FakeProvider(responses=[{
        "passages": [{"topic": "Tax", "from": 1, "to": 3}],
        "notes": [], "qa": [],
    }])
    sort_video(vid, provider=p1)

    p2 = FakeProvider(responses=[{
        "passages": [{"topic": "SMSF", "from": 1, "to": 3}],
        "notes": [], "qa": [],
    }])
    result = sort_video(vid, provider=p2)

    assert result["ok"] is True
    assert "SMSF" in result["topics"]
    # Tax mappings should be gone
    topics = db.get_topics()
    # Tax topic may still exist but should have 0 cues for this video
    tax_rows = [t for t in topics if t["name"] == "Tax"]
    assert all(t["cue_count"] == 0 for t in tax_rows)


def test_sort_fails_gracefully_on_llm_error(tmp_db):
    class FailProvider(LLMProvider):
        def _call(self, s, p):
            raise ValueError("bad")

    vid = _add_video(["hello world"])
    result = sort_video(vid, provider=FailProvider())

    assert result["ok"] is False
    assert "error" in result
