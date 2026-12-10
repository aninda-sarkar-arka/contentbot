import uuid

import app.db as db
from app.decisions.extractor import extract_decisions, VOICE_CATS
from app.llm.fake import FakeProvider
from app.llm.provider import LLMProvider


def _cues(*texts):
    return [{"speaker": "", "text": t} for t in texts]


def _add_decision(subject="Reel length", cat="format", text="Keep reels to 1 minute."):
    did = "d-" + str(uuid.uuid4())[:8]
    db.add_decision(
        id=did, subject=subject, cat=cat, text=text, who="Shabab",
        date="2026-01-01", status="active", clash=[],
    )
    return did


def test_extract_finds_rules(tmp_db):
    cues = _cues("Reels should be 45 seconds.", "That is what we decided.")
    provider = FakeProvider(responses=[{
        "items": [{
            "subject": "Reel length",
            "cat": "format",
            "text": "Keep reels to 45 seconds.",
            "from": 1, "to": 2,
            "who": "Shabab",
            "status": "agreed",
            "relation": "new",
            "with": [],
            "why": "",
            "note": "",
        }]
    }])
    result = extract_decisions(cues, "2026-01-01", [], provider=provider)

    assert result["ok"] is True
    assert len(result["items"]) == 1
    item = result["items"][0]
    assert item["subject"] == "Reel length"
    assert item["cat"] == "format"
    assert item["relation"] == "new"


def test_extract_tags_conflict(tmp_db):
    did = _add_decision(text="Keep reels to 1 minute.")
    existing = db.list_decisions(status_filter="active")

    cues = _cues("Actually 30 seconds now.")
    provider = FakeProvider(responses=[{
        "items": [{
            "subject": "Reel length",
            "cat": "format",
            "text": "Keep reels to 30 seconds.",
            "from": 1, "to": 1,
            "who": "Shabab",
            "status": "agreed",
            "relation": "conflict",
            "with": [did],
            "why": "Earlier rule says 1 minute.",
            "note": "",
        }]
    }])
    result = extract_decisions(cues, "2026-02-01", existing, provider=provider)

    assert result["ok"] is True
    item = result["items"][0]
    assert item["relation"] == "conflict"
    assert did in item["with_ids"]
    assert "1 minute" in item["why"]


def test_extract_clamps_out_of_range(tmp_db):
    cues = _cues("Hello.")
    provider = FakeProvider(responses=[{
        "items": [{
            "subject": "Something",
            "cat": "other",
            "text": "A rule.",
            "from": 999, "to": 1000,
            "who": "?",
            "status": "agreed",
            "relation": "new",
            "with": [],
            "why": "",
            "note": "",
        }]
    }])
    result = extract_decisions(cues, "2026-01-01", [], provider=provider)

    assert result["ok"] is True
    item = result["items"][0]
    assert item["from_line"] <= len(cues)
    assert item["to_line"] <= len(cues)


def test_extract_skips_items_with_no_text(tmp_db):
    cues = _cues("Something was said.")
    provider = FakeProvider(responses=[{
        "items": [
            {"subject": "Empty", "cat": "other", "text": "", "from": 1, "to": 1,
             "who": "?", "status": "agreed", "relation": "new", "with": [], "why": "", "note": ""},
            {"subject": "Real", "cat": "format", "text": "Post daily.", "from": 1, "to": 1,
             "who": "?", "status": "agreed", "relation": "new", "with": [], "why": "", "note": ""},
        ]
    }])
    result = extract_decisions(cues, "2026-01-01", [], provider=provider)

    assert result["ok"] is True
    assert len(result["items"]) == 1
    assert result["items"][0]["subject"] == "Real"


def test_extract_llm_failure_returns_error(tmp_db):
    class FailProvider(LLMProvider):
        def _call(self, s, p):
            raise ValueError("model offline")

    result = extract_decisions(_cues("hello"), "2026-01-01", [], provider=FailProvider())
    assert result["ok"] is False
    assert "error" in result
