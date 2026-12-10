import app.db as db
from app.voice.profile import diff_lines, get_latest, save_version


def test_save_voice_version_stored(tmp_db):
    save_version("Be direct and clear.", "Initial profile")
    versions = db.list_voice_versions()
    assert len(versions) == 1
    assert versions[0]["profile_text"] == "Be direct and clear."
    assert versions[0]["change_note"] == "Initial profile"


def test_get_latest_returns_newest(tmp_db):
    db.add_voice_version("Version 1", "First")
    db.add_voice_version("Version 2", "Second")
    latest = db.get_latest_voice_profile()
    assert latest["profile_text"] == "Version 2"


def test_get_latest_returns_none_when_empty(tmp_db):
    result = get_latest()
    assert result["text"] == ""
    assert result["version"] is None


def test_diff_lines_detects_change():
    a = "line one\nline two\nline three"
    b = "line one\nline two changed\nline three"
    diff = diff_lines(a, b)
    removed = [d for d in diff if d["sign"] == "-"]
    added = [d for d in diff if d["sign"] == "+"]
    assert any("line two" in d["text"] and "changed" not in d["text"] for d in removed)
    assert any("line two changed" in d["text"] for d in added)


def test_diff_lines_identical_texts():
    text = "one\ntwo\nthree"
    assert diff_lines(text, text) == []


def test_diff_lines_empty_texts():
    assert diff_lines("", "") == []
