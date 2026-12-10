from app.ingest.fingerprint import compute
from app.ingest.parser import Cue


def _cue(text: str) -> Cue:
    return Cue(idx=0, start_ms=0, end_ms=1000, speaker="", text=text)


def test_same_content_same_hash():
    cues = [_cue("the quick brown fox"), _cue("jumps over the lazy dog")]
    assert compute(cues) == compute(cues)


def test_renamed_copy_same_hash():
    cues1 = [_cue("the quick brown fox"), _cue("jumps over the lazy dog")]
    cues2 = [_cue("the quick brown fox"), _cue("jumps over the lazy dog")]
    assert compute(cues1) == compute(cues2)


def test_case_insensitive():
    cues1 = [_cue("Hello World this is long enough")]
    cues2 = [_cue("hello world this is long enough")]
    assert compute(cues1) == compute(cues2)


def test_too_short_returns_empty():
    assert compute([_cue("hi")]) == ""


def test_empty_cues_returns_empty():
    assert compute([]) == ""


def test_whitespace_collapsed():
    cues1 = [_cue("hello   world  foo bar baz qux")]
    cues2 = [_cue("hello world foo bar baz qux")]
    assert compute(cues1) == compute(cues2)


def test_speaker_already_stripped_by_parser():
    # The parser strips speaker labels before fingerprinting; test that
    # two cues with the same text but different speaker produce the same fingerprint
    cues1 = [_cue("the quick brown fox jumps over")]
    cues2 = [_cue("the quick brown fox jumps over")]
    cues2[0].speaker = "Shabab"
    assert compute(cues1) == compute(cues2)
