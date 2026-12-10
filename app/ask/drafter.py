import re

import app.config as config

MODE_LABELS = {
    "reel": "short video reel hook (under 150 words, strong opening statement or question)",
    "post": "written post (LinkedIn-style, under 300 words, builds on an idea with the founder's perspective)",
}

ASK_SYSTEM = """You write content in the voice of {founder} from {org}.

VOICE GUIDE:
{profile}

RULES IN FORCE:
{rules}

TASK: Write a {mode_label} using the lines provided. Any text you put in quotation marks must come word-for-word from those lines. Do not invent quotes. You may use their ideas freely.

Reply with only JSON: {{"draft":"the full draft","line_ids":[N,N]}}
line_ids lists which lines you drew from (integers matching [line:N] labels).
Never use em dashes."""


def check_verbatim(draft_text: str, real_lines: list[str]) -> dict:
    """Check quoted strings in draft_text against real_lines.

    real_lines: the cue texts that were provided to the LLM.
    Returns {"clean": bool, "flagged": list[str]} where flagged are
    quoted strings not found in any real line.
    """
    quoted = re.findall(r'"([^"]{8,})"', draft_text)
    if not quoted:
        return {"clean": True, "flagged": []}

    real_lower = [t.strip().lower() for t in real_lines]
    flagged = []
    for q in quoted:
        q_lower = q.strip().lower()
        if not any(q_lower in r for r in real_lower):
            flagged.append(q)

    return {"clean": len(flagged) == 0, "flagged": flagged}


def draft(request: str, mode: str, retrieved_lines: list[dict], provider=None) -> dict:
    """Generate a draft using retrieved cue lines.

    Returns {"ok": bool, "draft": str, "line_ids": list[int], "flagged": list[str]}
    or {"ok": False, "error": str}.
    """
    if provider is None:
        from app.llm.provider import get_provider
        provider = get_provider()

    import app.db as db

    latest_voice = db.get_latest_voice_profile()
    profile_text = latest_voice["profile_text"] if latest_voice else "(no voice guide set)"

    active_decisions = db.list_decisions(status_filter="active")
    voice_rules = [
        d["text"] for d in active_decisions
        if d["cat"] in ("voice", "persona")
    ]
    rules_text = "\n".join("- " + r for r in voice_rules) if voice_rules else "(none)"

    mode_label = MODE_LABELS.get(mode, MODE_LABELS["reel"])

    system = ASK_SYSTEM.format(
        founder=config.FOUNDER_NAME,
        org=config.ORG_NAME,
        profile=profile_text[:2000],
        rules=rules_text[:1000],
        mode_label=mode_label,
    )

    lines_text = "\n".join(
        "[line:{}] {}{}".format(
            r["id"],
            (r["speaker"] + ": " if r.get("speaker") else ""),
            r["text"],
        )
        for r in retrieved_lines
    )
    prompt = "Request: {}\n\nLines to draw from:\n{}".format(request, lines_text)

    try:
        result = provider.generate(system, prompt)
    except Exception as e:
        return {"ok": False, "error": str(e), "draft": "", "line_ids": [], "flagged": []}

    draft_text = str(result.get("draft", "")).strip()
    if not draft_text:
        return {"ok": False, "error": "LLM returned empty draft", "draft": "", "line_ids": [], "flagged": []}

    raw_ids = result.get("line_ids", [])
    line_ids = []
    for x in (raw_ids if isinstance(raw_ids, list) else []):
        try:
            line_ids.append(int(x))
        except (TypeError, ValueError):
            pass

    real_texts = [r["text"] for r in retrieved_lines]
    verbatim = check_verbatim(draft_text, real_texts)

    return {
        "ok": True,
        "draft": draft_text,
        "line_ids": line_ids,
        "flagged": verbatim["flagged"],
    }
