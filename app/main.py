import re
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
templates = Jinja2Templates(directory=TEMPLATES_DIR)
templates.env.filters["ms_to_time"] = _ms_to_time
templates.env.filters["highlight"] = _highlight
templates.env.filters["fromjson"] = __import__("json").loads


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


@app.post("/library/{video_id}/enrich")
async def library_enrich(video_id: str):
    from app.ingest.enricher import enrich_video
    from app.knowledge.sorter import sort_video
    enrich_video(video_id)
    sort_video(video_id)
    return RedirectResponse(url=f"/library/{video_id}/transcript", status_code=303)


@app.get("/decisions")
async def decisions(request: Request):
    return templates.TemplateResponse(
        request=request, name="decisions.html", context={"active_tab": "decisions"}
    )


@app.get("/voice")
async def voice(request: Request):
    return templates.TemplateResponse(
        request=request, name="voice.html", context={"active_tab": "voice"}
    )


@app.get("/ask")
async def ask(request: Request):
    return templates.TemplateResponse(
        request=request, name="ask.html", context={"active_tab": "ask"}
    )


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
