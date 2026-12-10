"""Generate title and summary for an imported video using the configured LLM."""
from __future__ import annotations

import re

import app.config as config
import app.db as db
from app.llm.provider import LLMError, LLMProvider, get_provider

_MAX_LINES = 60

_SYSTEM = (
    "You read a video transcript excerpt and reply with ONLY valid JSON.\n"
    "Reply with exactly this structure:\n"
    '  {"title": "...", "summary": "..."}\n'
    "Rules:\n"
    "- title: 5-10 words, specific to what this video is mainly about\n"
    "- summary: 1-2 plain sentences describing the key point made\n"
    "- No em dashes. No other text outside the JSON."
)


def _apply_names(text: str, corrections: dict[str, str]) -> str:
    for heard, correct in corrections.items():
        text = re.sub(re.escape(heard), correct, text, flags=re.IGNORECASE)
    return text


def enrich_video(video_id: str, provider: LLMProvider | None = None) -> dict:
    """Generate and save title+summary for video_id.

    Returns {ok, title, summary} on success or {ok, error} on failure.
    Never raises - failures are logged and returned as ok=False.
    """
    if provider is None:
        provider = get_provider()

    cues = db.get_cues(video_id)
    if not cues:
        return {"ok": False, "error": "no cues"}

    lines = list(cues)[: _MAX_LINES]
    transcript = "\n".join(
        f"{c['idx'] + 1} {(c['speaker'] + ': ') if c['speaker'] else ''}{c['text']}"
        for c in lines
    )
    prompt = (
        f"Organisation: {config.ORG_NAME}\n"
        f"Founder: {config.FOUNDER_NAME}\n\n"
        f"TRANSCRIPT (first {len(lines)} lines):\n{transcript}"
    )

    try:
        data = provider.generate(_SYSTEM, prompt)
    except LLMError as e:
        return {"ok": False, "error": str(e)}

    title = str(data.get("title", "")).strip()[:200]
    summary = str(data.get("summary", "")).strip()[:1000]

    if not title:
        return {"ok": False, "error": "model returned empty title"}

    corrections = {r["heard"]: r["correct_name"] for r in db.list_names()}
    title = _apply_names(title, corrections)
    summary = _apply_names(summary, corrections)

    db.update_video_title(video_id, title)
    db.update_video_summary(video_id, summary)

    return {"ok": True, "title": title, "summary": summary}
