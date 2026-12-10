import json
import re
import uuid
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from markupsafe import Markup, escape

import app.db as db
from app.db import init_db
from app.ingest import importer
from app.search.fts import extract_query_words

TEMPLATES_DIR = str(__import__("pathlib").Path(__file__).parent / "web" / "templates")
STATIC_DIR = str(__import__("pathlib").Path(__file__).parent / "web" / "static")


def _ms_to_time(ms: int) -> str:
    s = ms // 1000
    h, rem = divmod(s, 3600)
    m, s = divmod(rem, 60)
    return f"{h:02d}:{m:02d}:{s:02d}"


def _highlight(text: str, words: list) -> Markup:
    escaped = str(escape(text))
    if not words:
        return Markup(escaped)
    pattern = "|".join(re.escape(w) for w in words)
    result = re.sub(f"({pattern})", r"<mark>\1</mark>", escaped, flags=re.IGNORECASE)
    return Markup(result)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    init_db()
    yield


app = FastAPI(title="Content Bot", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
def _strftime(ts: float) -> str:
    import datetime
    return datetime.datetime.fromtimestamp(float(ts)).strftime("%Y-%m-%d %H:%M")


templates = Jinja2Templates(directory=TEMPLATES_DIR)
templates.env.filters["ms_to_time"] = _ms_to_time
templates.env.filters["highlight"] = _highlight
templates.env.filters["fromjson"] = __import__("json").loads
templates.env.filters["strftime"] = _strftime
templates.env.filters["tojson"] = __import__("json").dumps


@app.get("/")
def home() -> RedirectResponse:
    return RedirectResponse(url="/library")


@app.get("/library")
async def library(request: Request, msg: str = ""):
    videos = db.list_videos()
    return templates.TemplateResponse(
        request=request, name="library.html",
        context={"active_tab": "library", "videos": videos, "msg": msg},
    )


@app.post("/library/fetch")
async def library_fetch(url: str = Form(...)):
    from app.fetch.youtube import fetch_youtube
    from app.ingest.importer import import_file
    result = fetch_youtube(url.strip(), __import__("app.config", fromlist=["INBOX_PATH"]).INBOX_PATH)
    if not result["ok"]:
        return RedirectResponse(url=f"/library?msg=fetch_failed:{result['error'][:80]}", status_code=303)
    imp = import_file(__import__("pathlib").Path(result["file"]))
    return RedirectResponse(url=f"/library?msg={imp['status']}", status_code=303)


@app.post("/library/upload")
async def library_upload(file: UploadFile = File(...)):
    raw = await file.read()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = raw.decode("latin-1")
    result = importer.import_content(file.filename or "upload.srt", text)
    return RedirectResponse(url=f"/library?msg={result['status']}", status_code=303)


@app.post("/library/{video_id}/rename")
async def library_rename(video_id: str, title: str = Form(...)):
    db.update_video_title(video_id, title)
    return RedirectResponse(url="/library", status_code=303)


@app.post("/library/{video_id}/delete")
async def library_delete(video_id: str):
    db.delete_video(video_id)
    return RedirectResponse(url="/library", status_code=303)


@app.get("/library/{video_id}/transcript")
async def transcript(request: Request, video_id: str):
    video = db.get_video(video_id)
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    cues = db.get_cues(video_id)
    return templates.TemplateResponse(
        request=request, name="transcript.html",
        context={"active_tab": "library", "video": video, "cues": cues},
    )


@app.get("/search")
async def search(request: Request, q: str = ""):
    results = []
    query_words: list[str] = []
    if q.strip():
        query_words = extract_query_words(q)
        raw_results = db.search_cues(q)
        for r in raw_results:
            context = db.get_context_cues(r["video_id"], r["idx"])
            r["context_cues"] = [dict(c) for c in context]
        results = raw_results
        db.upsert_history("search", q.strip(), result_count=len(results))
    return templates.TemplateResponse(
        request=request, name="search.html",
        context={"active_tab": "search", "q": q, "results": results, "query_words": query_words},
    )


@app.get("/knowledge")
async def knowledge(request: Request):
    topics = db.get_topics()
    return templates.TemplateResponse(
        request=request, name="knowledge.html",
        context={"active_tab": "knowledge", "topics": topics},
    )


@app.get("/knowledge/{topic_id}")
async def knowledge_topic(request: Request, topic_id: int):
    topics = db.get_topics()
    topic = next((t for t in topics if t["id"] == topic_id), None)
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found")
    cues = db.get_topic_cues(topic_id, limit=200)
    return templates.TemplateResponse(
        request=request, name="knowledge_topic.html",
        context={"active_tab": "knowledge", "topic": topic, "cues": cues},
    )


@app.post("/knowledge/{topic_id}/brief")
async def knowledge_brief(topic_id: int):
    from app.knowledge.briefer import generate_brief
    generate_brief(topic_id)
    return RedirectResponse(url=f"/knowledge/{topic_id}", status_code=303)


@app.post("/library/{video_id}/enrich")
async def library_enrich(video_id: str):
    from app.ingest.enricher import enrich_video
    from app.knowledge.sorter import sort_video
    enrich_video(video_id)
    sort_video(video_id)
    return RedirectResponse(url=f"/library/{video_id}/transcript", status_code=303)


# ----- Decisions -----

_CAT_LABELS = {
    "format": "Format and length",
    "voice": "Voice and tone",
    "persona": "Persona and positioning",
    "focus": "Topics and focus",
    "process": "Posting and process",
    "other": "Other",
}


@app.get("/decisions")
async def decisions(request: Request, msg: str = ""):
    all_dec = db.list_decisions()
    active = [d for d in all_dec if d["status"] == "active"]
    pending = db.list_pending()
    old = [d for d in all_dec if d["status"] not in ("active", "pending")]
    grouped: dict[str, list] = {k: [] for k in _CAT_LABELS}
    for d in active:
        cat = d["cat"] if d["cat"] in _CAT_LABELS else "other"
        grouped[cat].append(d)
    return templates.TemplateResponse(
        request=request, name="decisions.html",
        context={
            "active_tab": "decisions",
            "grouped": grouped,
            "cat_labels": _CAT_LABELS,
            "pending": pending,
            "old": old,
            "msg": msg,
        },
    )


@app.post("/decisions/extract")
async def decisions_extract(
    request: Request,
    file: UploadFile | None = File(default=None),
    pasted: str = Form(default=""),
    meeting_date: str = Form(...),
):
    if file and file.filename:
        raw = await file.read()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("latin-1")
        source = file.filename
    elif pasted.strip():
        text = pasted
        source = "Pasted notes"
    else:
        return RedirectResponse(url="/decisions?msg=no_input", status_code=303)

    from app.decisions.extractor import extract_decisions, parse_meeting
    cues = parse_meeting(text)
    if not cues:
        return RedirectResponse(url="/decisions?msg=empty_file", status_code=303)

    existing = [dict(d) for d in db.list_decisions(status_filter="active")]
    result = extract_decisions(cues, meeting_date, existing)

    if not result["ok"]:
        return RedirectResponse(url="/decisions?msg=extract_failed", status_code=303)

    return templates.TemplateResponse(
        request=request, name="decisions_review.html",
        context={
            "active_tab": "decisions",
            "items": result["items"],
            "meeting_date": meeting_date,
            "source": source,
            "cat_labels": _CAT_LABELS,
            "existing_map": {d["id"]: d for d in existing},
        },
    )


@app.post("/decisions/save")
async def decisions_save(request: Request):
    form = await request.form()
    try:
        meta = json.loads(form.get("meta", "[]"))
    except (json.JSONDecodeError, TypeError):
        meta = []

    meeting_date = str(form.get("meeting_date", ""))
    source = str(form.get("source", ""))
    voice_changed = False
    voice_notes = []

    for i, item in enumerate(meta):
        if not form.get(f"keep_{i}"):
            continue
        subject = (str(form.get(f"subject_{i}") or item.get("subject", ""))).strip()
        cat = str(form.get(f"cat_{i}") or item.get("cat", "other"))
        text = (str(form.get(f"text_{i}") or item.get("text", ""))).strip()
        if not text:
            continue

        relation = item.get("relation", "new")
        with_ids = item.get("with_ids", [])
        why = item.get("why", "")
        who = item.get("who", "?")
        source_quote = item.get("source_quote", "")
        note = item.get("note", "")
        choice = str(form.get(f"choice_{i}", "later")) if relation == "conflict" else None

        if relation == "same":
            continue

        new_id = "d-" + str(uuid.uuid4())[:8]
        status = "active"
        clash: list[str] = []

        if relation == "conflict" and with_ids:
            if choice == "old":
                status = "dropped"
            elif choice == "later":
                status = "pending"
                clash = with_ids
            # choice=="new" or "both": status stays active, handle old below

        db.add_decision(
            id=new_id,
            subject=subject,
            cat=cat,
            text=text,
            who=who,
            date=meeting_date,
            status=status,
            clash=clash,
            source_quote=source_quote,
            why=why,
            note=note,
        )

        if relation == "conflict" and with_ids and status == "active":
            if choice == "new":
                for old_id in with_ids:
                    db.update_decision(old_id, status="replaced", replaced_by=new_id, clash=[])
            elif choice == "both":
                for old_id in with_ids:
                    db.update_decision(old_id, clash=[])

        if cat in ("voice", "persona") and status == "active":
            voice_changed = True
            voice_notes.append(text)

    if voice_changed:
        latest = db.get_latest_voice_profile()
        profile_text = latest["profile_text"] if latest else ""
        note_text = "Meeting {}: {}".format(meeting_date, " / ".join(voice_notes[:3]))
        db.add_voice_version(profile_text, note_text)

    return RedirectResponse(url="/decisions?msg=saved", status_code=303)


@app.post("/decisions/{decision_id}/toggle")
async def decisions_toggle(decision_id: str):
    row = db.get_decision(decision_id)
    if row:
        new_status = "off" if row["status"] == "active" else "active"
        db.update_decision(decision_id, status=new_status, clash=[])
    return RedirectResponse(url="/decisions", status_code=303)


@app.post("/decisions/{decision_id}/settle")
async def decisions_settle(decision_id: str, choice: str = Form(...)):
    row = db.get_decision(decision_id)
    if not row:
        return RedirectResponse(url="/decisions", status_code=303)
    clash_ids = json.loads(row["clash"] or "[]")
    if choice == "keep_new":
        db.update_decision(decision_id, status="active", clash=[])
        for old_id in clash_ids:
            db.update_decision(old_id, status="replaced", replaced_by=decision_id, clash=[])
    elif choice == "keep_old":
        db.update_decision(decision_id, status="dropped", clash=[])
    elif choice == "keep_both":
        db.update_decision(decision_id, status="active", clash=[])
        for old_id in clash_ids:
            db.update_decision(old_id, clash=[])
    return RedirectResponse(url="/decisions", status_code=303)


@app.post("/decisions/{decision_id}/delete")
async def decisions_delete(decision_id: str):
    db.delete_decision(decision_id)
    return RedirectResponse(url="/decisions", status_code=303)


# ----- Voice -----

@app.get("/voice")
async def voice(request: Request, msg: str = ""):
    from app.voice.profile import get_latest, diff_lines
    current = get_latest()
    versions_raw = db.list_voice_versions(limit=20)
    versions = [dict(v) for v in versions_raw]
    # Attach diff to each version (vs previous)
    for i, v in enumerate(versions):
        prev = versions[i + 1] if i + 1 < len(versions) else None
        v["diff"] = diff_lines(prev["profile_text"] if prev else "", v["profile_text"])
    return templates.TemplateResponse(
        request=request, name="voice.html",
        context={
            "active_tab": "voice",
            "current_text": current["text"],
            "versions": versions,
            "msg": msg,
        },
    )


@app.post("/voice/save")
async def voice_save(profile_text: str = Form(...), change_note: str = Form(default="")):
    from app.voice.profile import save_version
    save_version(profile_text.strip(), change_note.strip() or "Profile updated")
    return RedirectResponse(url="/voice?msg=saved", status_code=303)


@app.post("/voice/restore/{version_id}")
async def voice_restore(version_id: str):
    with db.get_db() as conn:
        row = conn.execute(
            "SELECT * FROM voice_versions WHERE id=?", (version_id,)
        ).fetchone()
    if row:
        db.add_voice_version(
            row["profile_text"],
            "Restored version from {}".format(
                __import__("datetime").datetime.fromtimestamp(row["created_at"]).strftime("%Y-%m-%d %H:%M")
            ),
        )
    return RedirectResponse(url="/voice?msg=restored", status_code=303)


@app.get("/ask")
async def ask(request: Request, result_id: str = ""):
    history_items = db.list_history("ask")
    result = None
    cited_cues: list = []
    if result_id:
        for item in history_items:
            if item["id"] == result_id:
                try:
                    result = json.loads(item["answer"])
                    if result.get("line_ids"):
                        cited_cues = db.get_cues_by_ids(result["line_ids"])
                except (json.JSONDecodeError, TypeError):
                    pass
                break
    return templates.TemplateResponse(
        request=request, name="ask.html",
        context={
            "active_tab": "ask",
            "history_items": history_items,
            "result": result,
            "cited_cues": cited_cues,
            "result_id": result_id,
        },
    )


@app.post("/ask")
async def ask_post(query: str = Form(...), mode: str = Form(default="reel")):
    from app.ask.retriever import retrieve
    from app.ask.drafter import draft
    retrieved = retrieve(query.strip())
    result = draft(query.strip(), mode, retrieved)
    answer_json = json.dumps({
        "draft": result.get("draft", ""),
        "line_ids": result.get("line_ids", []),
        "flagged": result.get("flagged", []),
        "mode": mode,
        "ok": result.get("ok", False),
        "error": result.get("error", ""),
    })
    db.upsert_history("ask", query.strip(), answer=answer_json)
    items = db.list_history("ask")
    latest = next((i for i in items if i["query"] == query.strip()), None)
    redir = f"/ask?result_id={latest['id']}" if latest else "/ask"
    return RedirectResponse(url=redir, status_code=303)


@app.get("/history")
async def history(request: Request):
    items = db.list_history("search")
    return templates.TemplateResponse(
        request=request, name="history.html",
        context={"active_tab": "history", "items": items},
    )


@app.post("/history/{item_id}/delete")
async def history_delete(item_id: str):
    db.delete_history_item(item_id)
    return RedirectResponse(url="/history", status_code=303)
