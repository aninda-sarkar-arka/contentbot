from __future__ import annotations

from app.llm.provider import LLMProvider

_DEFAULT_TITLE = {"title": "Test Video", "summary": "A short test summary."}
_DEFAULT_SORT = {
    "passages": [{"topic": "Strategy and portfolio", "from": 1, "to": 5}],
    "notes": [
        {
            "topic": "Strategy and portfolio",
            "from": 1,
            "to": 5,
            "point": "Start with the goal before buying property.",
            "kind": "advice",
        }
    ],
    "qa": [],
}


class FakeProvider(LLMProvider):
    """Returns scripted responses. For tests and when no model is installed."""

    def __init__(self, responses: list[dict] | None = None) -> None:
        self._queue: list[dict] = list(responses or [])
        self._call_count = 0

    def _call(self, system: str, prompt: str) -> dict:
        self._call_count += 1
        if self._queue:
            return self._queue.pop(0)
        # Guess from context keywords
        if "title" in system.lower():
            return dict(_DEFAULT_TITLE)
        return dict(_DEFAULT_SORT)
