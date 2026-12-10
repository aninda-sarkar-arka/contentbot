import uuid

import pytest

import app.db as db
from app.ingest.parser import Cue


def _add_video(cue_texts: list[str]) -> str:
    vid = str(uuid.uuid4())
    db.add_video(
        id=vid,
        original_file_name=f"{vid}.srt",
        title="Test Video",
        date="2026-01-01",
        guess_date=False,
        speakers=[],
        fingerprint=vid,  # unique so duplicates never trigger
    )
    cues = [
        Cue(idx=i, start_ms=i * 1000, end_ms=(i + 1) * 1000, speaker="", text=t)
        for i, t in enumerate(cue_texts)
    ]
    db.add_cues(vid, cues)
    return vid


def test_rate_does_not_match_strategy(tmp_db):
    _add_video([
        "strategy. That is backwards.",
        "The rate of return matters.",
    ])
    results = db.search_cues("rate")
    texts = [r["text"].lower() for r in results]
    assert "strategy. that is backwards." not in texts
    assert any("rate of return" in t for t in texts)


def test_stem_match_rates(tmp_db):
    _add_video([
        "The rate of return matters.",
        "The rates are rising.",
    ])
    results = db.search_cues("rate")
    texts = [r["text"].lower() for r in results]
    assert any("rates are rising" in t for t in texts)


def test_phrase_search(tmp_db):
    _add_video([
        "Start with the goal. Number one: cash flow.",
        "Cash is king.",
        "The flow of money matters.",
    ])
    results = db.search_cues('"cash flow"')
    texts = [r["text"].lower() for r in results]
    assert all("cash flow" in t for t in texts)
    assert not any(t == "cash is king." for t in texts)
    assert not any("flow of money" in t for t in texts)


def test_multi_word_requires_all(tmp_db):
    _add_video([
        "cash flow is important",
        "cash is king",
        "flow of money",
    ])
    results = db.search_cues("cash flow")
    texts = [r["text"].lower() for r in results]
    assert any("cash flow" in t for t in texts)
    assert "cash is king" not in texts
    assert "flow of money" not in texts


def test_empty_query_returns_nothing(tmp_db):
    _add_video(["hello world"])
    assert db.search_cues("") == []
    assert db.search_cues("   ") == []


def test_history_keeps_ten(tmp_db):
    for i in range(12):
        db.upsert_history("search", f"query {i}")
    items = db.list_history("search")
    assert len(items) == 10


def test_history_dedupes_on_same_query(tmp_db):
    db.upsert_history("search", "hello")
    db.upsert_history("search", "hello")
    items = db.list_history("search")
    assert len(items) == 1


def test_history_delete(tmp_db):
    db.upsert_history("search", "hello")
    items = db.list_history("search")
    db.delete_history_item(items[0]["id"])
    assert db.list_history("search") == []
