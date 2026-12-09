# Content Bot

A local, free library of a founder's video subtitles (SRT files). It keeps the exact words, timestamps, dates and speakers, lets you search any word or phrase, sorts lines into topics, tracks content decisions and tone over time, and writes reel and post ideas in the founder's own voice from his real lines.

Runs on one PC. No paid API. Python, FastAPI, SQLite, and a small local model through Ollama.

Status: planning done, no code yet. See `docs/PLAN.md`.

## Where things are

| Path | What |
|---|---|
| `docs/DESIGN.md` | Why it exists, what it must do, how it is built |
| `docs/PLAN.md` | Phases with checkboxes and exit checks |
| `docs/SESSION_LOG.md` | Written by the agent after every session: done, pending, issues |
| `AGENTS.md` | Rules and the session routine for any coding agent (`CLAUDE.md` points to it) |
| `samples/` | Three fake SRT files for tests and demos |
| `reference/` | The old Claude-artifact modules, read-only, for porting logic |
| `data/` | Your database and inbox. Gitignored. Real videos go here, never in git |

## Quick start

```
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Mac / Linux
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Open http://localhost:8000

```
pytest                        # run tests
```

Add SRT files via the Library tab once Phase 1 is done.

## Data

This repository contains only fake sample data. Real videos belong to the company that made them, so load them only with the owner's permission.

## Working with an agent

Open the folder in VS Code, start your coding agent, and tell it: "Follow AGENTS.md." It will read the session log, work on the current phase, and write what it did, what is pending and what went wrong before it stops.
