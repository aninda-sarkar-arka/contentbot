import pytest

from app.llm.fake import FakeProvider
from app.llm.provider import LLMError, LLMProvider, extract_json


# --- extract_json ---

def test_extract_json_clean():
    assert extract_json('{"a": 1}') == {"a": 1}


def test_extract_json_with_preamble():
    assert extract_json('Here you go: {"a": 1} done.') == {"a": 1}


def test_extract_json_raises_on_garbage():
    with pytest.raises(ValueError):
        extract_json("not json at all")


# --- FakeProvider ---

def test_fake_returns_scripted_response():
    p = FakeProvider(responses=[{"title": "My Video", "summary": "A test."}])
    result = p.generate("system", "prompt")
    assert result == {"title": "My Video", "summary": "A test."}


def test_fake_pops_queue_in_order():
    p = FakeProvider(responses=[{"a": 1}, {"b": 2}])
    assert p.generate("", "") == {"a": 1}
    assert p.generate("", "") == {"b": 2}


def test_fake_uses_title_default_when_queue_empty():
    p = FakeProvider()
    result = p.generate("Generate a title", "")
    assert "title" in result


def test_fake_uses_sort_default_when_queue_empty():
    p = FakeProvider()
    result = p.generate("Sort this transcript", "")
    assert "passages" in result


# --- Retry logic ---

class _BadThenGood(LLMProvider):
    def __init__(self):
        self.calls = 0

    def _call(self, system, prompt):
        self.calls += 1
        if self.calls == 1:
            raise ValueError("bad json on first try")
        return {"title": "Recovered"}


class _AlwaysBad(LLMProvider):
    def _call(self, system, prompt):
        raise ValueError("always bad")


def test_provider_retries_once_on_bad_output():
    p = _BadThenGood()
    result = p.generate("", "")
    assert result["title"] == "Recovered"
    assert p.calls == 2


def test_provider_raises_llmerror_after_max_retries():
    p = _AlwaysBad()
    with pytest.raises(LLMError):
        p.generate("", "")
