BRIEF_SYSTEM = (
    "Write a 2-3 sentence summary of the topic below using only the provided lines. "
    "Cite line IDs inline using [line:N] format after the claim. "
    "Reply with only JSON: {\"brief\": \"summary text here.\"}. "
    "Never use em dashes."
)


def generate_brief(topic_id: int, provider=None) -> dict:
    """Generate a brief for a topic using the LLM.

    Returns {"ok": bool, "brief": str} or {"ok": False, "error": str}.
    """
    if provider is None:
        from app.llm.provider import get_provider
        provider = get_provider()

    import app.db as db

    topics = db.get_topics()
    topic = next((t for t in topics if t["id"] == topic_id), None)
    if not topic:
        return {"ok": False, "error": "topic not found"}

    cues = db.get_topic_cues(topic_id, limit=100)
    if not cues:
        return {"ok": False, "error": "no lines for this topic"}

    lines = "\n".join(
        "[line:{}] {}{}".format(
            c["id"],
            (c["speaker"] + ": " if c.get("speaker") else ""),
            c["text"],
        )
        for c in cues
    )
    prompt = "Topic: {}\n\nLines:\n{}".format(topic["name"], lines)

    try:
        result = provider.generate(BRIEF_SYSTEM, prompt)
    except Exception as e:
        return {"ok": False, "error": str(e)}

    brief = str(result.get("brief", "")).strip()
    if not brief:
        return {"ok": False, "error": "empty brief from LLM"}

    db.update_topic_brief(topic_id, brief)
    return {"ok": True, "brief": brief}
