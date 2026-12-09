# Session log

The agent writes an entry here after every session, newest first. Do it after each meaningful chunk of work too, not only at the end, because a session can stop without warning.

Keep each entry under about 25 lines. Say what is true, including what did not work.

## Template (copy this, fill it in)

```
## Session N: YYYY-MM-DD, <short title>
Agent: <which tool or model>   Phase: <number and name>

### Done
- <what changed, in plain words, with file names>

### Pending
- <what is left in this phase, and what to do next, in order>

### Issues
- <what went wrong or is unclear: the symptom, what was tried, what is still open. Write "none" if none>

### Decisions
- <any choice made that is not in DESIGN.md, and why>

### State
- Tests: <pass count / fail count, or not run>
- Last commit: <hash and message, or none>
```

---

## Session 1: 2026-12-09, Phase 0 skeleton
Agent: Claude Sonnet 4.6 (Claude Code)   Phase: 0 - Skeleton

### Done
- Approved DESIGN.md (status changed from DRAFT to APPROVED on 2026-12-09)
- Created full folder layout: app/, app/web/templates/, app/web/static/, tests/
- requirements.txt (fastapi, uvicorn, jinja2, python-multipart, aiofiles, pytest, httpx)
- pyproject.toml with pytest pythonpath = ["."]
- app/config.py: all settings via environment variables with sensible defaults
- app/schema.sql: all tables from DESIGN (videos, cues, cues_fts with FTS5 triggers, topics, cue_topics, qa, decisions, voice_versions, names, history, upload_log)
- app/db.py: init_db(), get_db() context manager, creates data/ directory on first use
- app/main.py: lifespan calling init_db, 7 tab routes + home redirect
- base.html: tab bar, header, light/dark theme toggle (FOUC-free inline script), no JS framework
- 7 tab templates extending base.html, all showing empty states
- style.css: violet accent, CSS variables for light/dark, Sora/IBM Plex fonts via Google Fonts with system font fallback for offline use
- tests/test_smoke.py: 2 tests (all tabs return 200; root redirects to /library)
- Updated README Quick start and AGENTS.md Commands sections
- git init, first commit b1ef729

### Pending
- Phase 1: SRT parser, duplicate detection, library page, FTS5 search, search page, history
- Write Phase 1 task list at the bottom of its section in PLAN.md before starting

### Issues
- Starlette 1.10.0 (installed with fastapi 0.166.0) changed TemplateResponse to require request= and name= as kwargs; the old positional (name, context-dict) API throws TypeError. Fixed in main.py.
- FastAPI 0.166.0 / Starlette 1.10.0 warn that httpx is deprecated for TestClient; install httpx2. Not blocking now, but Phase 1 should switch the test dependency or suppress the warning.

### Decisions
- Used Google Fonts @import with system font fallbacks rather than shipping font files, so the app works offline (system fonts) without extra setup. Font files can be downloaded and hosted locally later.
- DB_PATH read from app.config at import time; tests patch app.db.DB_PATH directly after reloading config. Good enough for Phase 0; Phase 1 should introduce a proper conftest fixture.

### State
- Tests: 2 passed / 0 failed (pytest 9.2.0, Python 3.12.6)
- Last commit: b1ef729 "Phase 0: skeleton app, schema, smoke tests"

---

## Session 0: 2026-12-09, planning
Agent: Claude (chat)   Phase: before Phase 0

### Done
- Agreed with Arka to rebuild Content Bot as a clean standalone project (approach A) instead of moving the old page across.
- Wrote README.md, AGENTS.md, CLAUDE.md, docs/DESIGN.md, docs/PLAN.md and this log.
- Copied the old artifact into reference/ (the finished page and its modules, read-only, JavaScript, for porting logic) and three fake sample SRTs into samples/.

### Pending
- Arka reads and approves docs/DESIGN.md (the status line at the top says DRAFT).
- Arka sends: RAM, GPU or not, Windows or Mac, Python version. Needed before Phase 2.
- Arka asks Shabab about using the real 38 videos here and about showing the project publicly. Until then: samples only.
- Next session: start Phase 0 (skeleton), after writing a short task list for it at the bottom of its section in PLAN.md.

### Issues
- No code exists yet. Nothing has been run.
- The old Ask feature was only ever tested against a simulated Claude, never a live model. Do not assume the old prompts work on a small local model.
- The old modules use Claude's page runtime (`window.claude`, its database). They cannot be copied as they are. Port the logic and the prompts only.
- The real 38 videos are still only in the old artifact library. They have not been exported.

### Decisions
- Date rule, title rule and the Jinja2 plus plain JavaScript front end are the planner's calls, marked in DESIGN.md. Change them if wrong.

### State
- Tests: not run (no code)
- Last commit: none (no repository yet)
