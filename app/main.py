from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.db import init_db

TEMPLATES_DIR = str(__import__("pathlib").Path(__file__).parent / "web" / "templates")
STATIC_DIR = str(__import__("pathlib").Path(__file__).parent / "web" / "static")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    init_db()
    yield


app = FastAPI(title="Content Bot", lifespan=lifespan)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
templates = Jinja2Templates(directory=TEMPLATES_DIR)


@app.get("/")
def home() -> RedirectResponse:
    return RedirectResponse(url="/library")


@app.get("/library")
async def library(request: Request):
    return templates.TemplateResponse(request=request, name="library.html", context={"active_tab": "library"})


@app.get("/search")
async def search(request: Request):
    return templates.TemplateResponse(request=request, name="search.html", context={"active_tab": "search"})


@app.get("/knowledge")
async def knowledge(request: Request):
    return templates.TemplateResponse(request=request, name="knowledge.html", context={"active_tab": "knowledge"})


@app.get("/decisions")
async def decisions(request: Request):
    return templates.TemplateResponse(request=request, name="decisions.html", context={"active_tab": "decisions"})


@app.get("/voice")
async def voice(request: Request):
    return templates.TemplateResponse(request=request, name="voice.html", context={"active_tab": "voice"})


@app.get("/ask")
async def ask(request: Request):
    return templates.TemplateResponse(request=request, name="ask.html", context={"active_tab": "ask"})


@app.get("/history")
async def history(request: Request):
    return templates.TemplateResponse(request=request, name="history.html", context={"active_tab": "history"})
