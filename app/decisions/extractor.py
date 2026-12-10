import app.config as config

MEETING_RULES = """Extract every decision and standing rule about content marketing from the meeting below.
Organisation: {org}. Founder: {founder}.

Include: format and length, posting schedule, tone and voice, persona, audience, topics, calls to action, workflow.
Skip: small talk, personal details, client information, ideas that were only floated with no decision.

For each rule provide:
subject: 3-6 words naming the topic (e.g. "Reel length"). Reuse an existing subject when it covers the same thing.
cat: exactly one of format, voice, persona, focus, process, other.
text: one clear instruction keeping exact figures.
from: first supporting line number.
to: last supporting line number.
who: who decided it, or "?".
status: "agreed" if clearly decided, else "unclear".
relation: compare with EXISTING DECISIONS below. Use "new" if none match, "same" if it only restates one, "adds" if it adds detail without clashing, "conflict" if both cannot be followed as written.
with: list of existing decision IDs it relates to (empty list if none).
why: for a conflict, one sentence on exactly what clashes. Otherwise "".
note: if the meeting changed its own mind, record what was said earlier. Otherwise "".

Never use em dashes.

Reply with only JSON:
{{"items":[{{"subject":"Reel length","cat":"format","text":"Keep reels to 45 seconds.","from":12,"to":14,"who":"Shabab","status":"agreed","relation":"conflict","with":["d-abc"],"why":"Earlier rule says 1 minute.","note":""}}]}}
No decisions found: {{"items":[]}}"""

VALID_CATS = frozenset(("format", "voice", "persona", "focus", "process", "other"))
VOICE_CATS = frozenset(("voice", "persona"))


def parse_meeting(text: str) -> list[dict]:
    """Parse meeting text: try SRT/VTT first, fall back to plain lines."""
    from app.ingest.parser import parse
    cues = parse(text)
    if cues:
        return [{"speaker": c.speaker, "text": c.text} for c in cues]
    lines = [l.strip() for l in text.replace("\r", "").split("\n") if l.strip()]
    return [{"speaker": "", "text": l} for l in lines]


def extract_decisions(
    cues: list[dict],
    date: str,
    existing_decisions: list,
    provider=None,
) -> dict:
    """Extract decisions from meeting cues.

    cues: list of {"speaker": str, "text": str}
    existing_decisions: list of db.Row or dict with id, subject/attribute, text
    Returns {"ok": bool, "items": [...], "error": str}
    """
    if provider is None:
        from app.llm.provider import get_provider
        provider = get_provider()

    existing_text = "\n".join(
        "{} | {} | {} | {} | {}".format(
            d["id"],
            d["date"] or "",
            d["cat"] if "cat" in d.keys() else "other",
            d["subject"] if "subject" in d.keys() else (d["attribute"] if "attribute" in d.keys() else ""),
            d["text"],
        )
        for d in existing_decisions
    ) or "(none)"

    n = len(cues)
    cue_lines = "\n".join(
        "{} {}{}".format(
            i + 1,
            (c["speaker"] + ": " if c.get("speaker") else ""),
            c["text"],
        )
        for i, c in enumerate(cues)
    )

    system = MEETING_RULES.format(org=config.ORG_NAME, founder=config.FOUNDER_NAME)
    prompt = "EXISTING DECISIONS:\n{}\n\nMEETING DATE: {}\n\nMEETING:\n{}".format(
        existing_text, date, cue_lines
    )

    try:
        data = provider.generate(system, prompt)
    except Exception as e:
        return {"ok": False, "error": str(e), "items": []}

    raw_items = data.get("items", [])
    if not isinstance(raw_items, list):
        return {"ok": False, "error": "LLM returned unexpected structure", "items": []}

    results = []
    for x in raw_items:
        if not isinstance(x, dict):
            continue
        subject = str(x.get("subject", "")).strip()[:60] or "Untitled"
        text = str(x.get("text", "")).strip()[:500]
        if not text:
            continue

        cat = x.get("cat", "other")
        if cat not in VALID_CATS:
            cat = "other"

        from_line = max(1, int(x.get("from") or 0))
        to_line = min(n, max(from_line, int(x.get("to") or from_line)))
        # Clamp to actual cue range
        from_line = min(from_line, n)
        to_line = min(to_line, n)

        quote_cues = cues[from_line - 1:to_line] if n > 0 and from_line <= n else []
        source_quote = " / ".join(
            ("{}{}".format(c["speaker"] + ": " if c.get("speaker") else "", c["text"]))
            for c in quote_cues[:5]
        )

        relation = x.get("relation", "new")
        if relation not in ("new", "same", "adds", "conflict"):
            relation = "new"
        with_ids = [str(w) for w in (x.get("with") or []) if w]
        if relation != "new" and not with_ids:
            relation = "new"

        results.append({
            "subject": subject,
            "cat": cat,
            "text": text,
            "who": str(x.get("who", "?"))[:40],
            "agreed": x.get("status") == "agreed",
            "relation": relation,
            "with_ids": with_ids,
            "why": str(x.get("why", ""))[:300],
            "note": str(x.get("note", ""))[:300],
            "source_quote": source_quote,
            "from_line": from_line,
            "to_line": to_line,
        })

    return {"ok": True, "items": results}
