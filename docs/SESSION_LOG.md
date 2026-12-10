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

## Session 6: 2026-12-10, Phase 5 - Auto-fetch
Agent: Claude Sonnet 4.6 (Claude Code)   Phase: 5 - Auto-fetch

### Done
- requirements.txt: added yt-dlp; faster-whisper documented as optional soft dependency
- app/fetch/youtube.py: download_captions (tries manual subs then auto-generated), download_audio, fetch_youtube(url, inbox_path)
- app/fetch/transcriber.py: wraps faster-whisper, fails gracefully with helpful message if not installed
- app/fetch/cli.py: python -m app.fetch.cli <url> - downloads, imports, prints result
- tests/test_fetch.py: 6 tests - captions downloaded, none found, full pipeline, transcriber error without faster-whisper
- app/main.py: POST /library/fetch convenience route
- library.html: Fetch from YouTube details section with URL input

### Pending
- Phase 6: optional extras (decide one at a time)
- yt-dlp not tested against a real YouTube URL (requires internet); mocked in tests

### Issues
- Initial test for faster_whisper missing used wrong mock approach (patching sys.modules with None on transcriber reload); fixed by testing transcriber.py directly instead

### Decisions
- faster-whisper is a soft dependency - omitting it disables audio transcription but captions still work
- CB_WHISPER_MODEL env var selects model size (default: tiny for low-RAM machines)
- Instagram/Facebook fetch stays manual as PLAN specifies

### State
- Tests: 70 passed, 0 failed
- Last commit: 36a53f5 Phase 4 (Phase 5 not yet committed)

---

## Session 5: 2026-12-10, Phase 4 - Ask
Agent: Claude Sonnet 4.6 (Claude Code)   Phase: 4 - Ask

### Done
- app/ask/retriever.py: retrieve() wraps db.search_cues to find matching lines
- app/ask/drafter.py: draft() builds prompt from voice profile + active decisions + retrieved lines; check_verbatim() flags quoted strings not in retrieved lines
- app/db.py: get_cues_by_ids() for showing cited lines after draft
- tests/test_ask.py: 6 tests - verbatim check (flags fabricated, passes real, no quotes ok), draft returns ok result, fabricated quote flagged, ask history stored
- app/main.py: GET /ask (form + result by result_id + history), POST /ask (retrieve, draft, store, redirect)
- ask.html: request textarea, mode radio (reel/post), draft result card with copy button, cited lines with timestamps, flagged-quote warning, ask history list

### Pending
- Phase 5: auto-fetch (yt-dlp)
- Phase 6: optional extras

### Issues
- None. 64 tests pass.

### Decisions
- Verbatim check compares against the lines passed to the LLM (not all cues) - fabrication is defined as a quote not in the provided retrieval context
- Draft uses FTS search for retrieval (meaning search deferred to Phase 6)
- History uses existing history table (kind="ask") with answer field storing JSON

### State
- Tests: 64 passed, 0 failed
- Last commit: f6661b0 Phase 3 (Phase 4 not yet committed)

---

## Session 4: 2026-12-10, Phase 3 - knowledge, decisions, voice history
Agent: Claude Sonnet 4.6 (Claude Code)   Phase: 3 - Knowledge, decisions, voice history

### Done
- Schema migration v3: added subject, cat, who, clash, replaced_by, why, note, source_quote to decisions table
- app/db.py: add_decision, get_decision, list_decisions, update_decision, delete_decision, list_pending; add_voice_version, list_voice_versions, get_latest_voice_profile, update_topic_brief
- app/decisions/extractor.py: MEETING_RULES prompt (shortened for small models), extract_decisions(), parse_meeting() (SRT or plain text)
- app/knowledge/briefer.py: generate_brief() - LLM summary for a topic, cites line IDs
- app/voice/profile.py: save_version, get_latest, diff_lines (LCS-based)
- app/main.py: 10 new routes - knowledge topic detail, topic brief, decisions CRUD, decisions extract/save/settle, voice profile save/restore
- Templates: knowledge_topic.html (cue lines by video, brief, generate-brief button); decisions.html (pending cards, decisions by category, meeting upload); decisions_review.html (per-item checkboxes, conflict resolution radio buttons); voice.html (profile editor, version history with diff, restore)
- knowledge.html: topic cards now link to detail page

### Pending
- Phase 4: Ask (retrieval, draft, verbatim check)
- UI not tested in browser this session - routes all load but visual inspection pending

### Issues
- decisions_review.html uses `tojson` filter to serialize extraction results as a hidden field for the review/save 2-step form; Jinja2 built-in `tojson` was not available, so a custom filter was added
- Voice template uses a `strftime` filter (custom, added to main.py)

### Decisions
- Decisions schema extended beyond DESIGN.md (added subject, cat, who, etc.) to match extraction output from LLM - noted divergence
- Meeting-extracted decisions with voice/persona category auto-snapshot the voice profile
- Topic brief generation gated on LLM provider (works with fake provider too, returns whatever the queue has)

### State
- Tests: 58 passed, 0 failed
- Last commit: e618ea9 Phase 2: local model (Phase 3 not yet committed)

---

## Session 3: 2026-12-10, Phase 2 - local model: titles, topics, names
Agent: Claude Sonnet 4.6 (Claude Code)   Phase: 2 - Local model

### Done
- app/llm/__init__.py, provider.py: LLMProvider ABC, LLMError, extract_json(), get_provider() factory, 2-retry wrapper
- app/llm/fake.py: FakeProvider with scripted queue; falls back to title/sort guesses from system prompt
- app/llm/ollama_provider.py: httpx POST to localhost:11434/api/generate with format:json, 120s timeout
- app/llm/doctor.py: checks Ollama running + model in tag list; `python -m app.llm.doctor`
- app/ingest/enricher.py: title + summary from first 60 cues; names corrections from DB applied to both
- app/knowledge/__init__.py, sorter.py: SORT_RULES prompt, 300-line chunks, validates line ranges and Q&A bounds, saves topics and Q&A
- app/db.py: update_video_summary, list_names, ensure_topic, add_cue_topic, clear_video_topics, clear_video_qa, add_qa, get_topics, get_topic_cues
- app/ingest/importer.py: calls enrich_video + sort_video when CB_LLM_PROVIDER != fake
- app/main.py: GET /knowledge with real topic data; POST /library/{id}/enrich
- app/web/templates/knowledge.html: topic cards with cue count, video count, brief; empty state with Ollama install instructions
- tests/test_llm.py: 7 tests; tests/test_enricher.py: 4 tests; tests/test_sorter.py: 5 tests

### Pending
- Phase 3: knowledge tabs, decisions, voice history
- Arka should install Ollama to unlock real enrichment:
  1. Download from https://ollama.com and install
  2. Run: `ollama pull llama3.2:3b`
  3. Set env var: `CB_LLM_PROVIDER=ollama` (and optionally `CB_LLM_MODEL=llama3.2:3b`)
  4. Re-import files or use the Enrich button on any transcript page

### Issues
- Ollama not yet installed on Arka's machine - all Phase 2 tests use FakeProvider only. Real model untested.
- Hardware: i5-1135G7, 8 GB RAM, Intel Iris Xe. llama3.2:3b needs ~2.5 GB RAM, runs CPU-only on this machine.

### Decisions
- Model chosen: llama3.2:3b (fits in 8 GB, free, no GPU needed)
- Topic sort uses 300-line chunks to stay within small-model context window
- Out-of-range line numbers from LLM are silently dropped (clamped to chunk bounds), not errored
- Enrichment gated on `config.LLM_PROVIDER != "fake"` - no auto-enrichment during import tests

### State
- Tests: 47 passed, 0 failed
- Last commit: 3aea556 docs: Phase 0 complete - update PLAN checkboxes and SESSION_LOG (Phase 2 not yet committed)

---

## Session 2: 2026-12-10, Phase 1 - library and search
Agent: Claude Sonnet 4.6 (Claude Code)   Phase: 1 - Library and search, no AI

### Done
- tests/conftest.py: tmp_path DB fixture (monkeypatches CB_DB_PATH, reloads config, calls init_db)
- tests/test_parser.py: 12 tests - CRLF, BOM, multiline, HTML, speaker, VTT dot, out-of-order, stable indices
- tests/test_fingerprint.py: 7 tests - same hash, case-insensitive, too short = empty, whitespace collapse
- tests/test_search.py: 8 tests - "rate" not in "strategy", stem match (rates), phrase search, multi-word AND, history keep-10, dedup, delete
- app/ingest/parser.py, fingerprint.py, importer.py - SRT/VTT parser, fingerprint, inbox importer (were already written in a previous uncommitted session)
- app/ingest/cli.py: scan data/inbox/, import each .srt/.vtt file, print summary
- app/search/fts.py: query builder (phrase and AND), extract_query_words, exact_rank (was already written)
- app/db.py: full set of DB functions for Phase 1 (was already written)
- app/main.py: upload, rename, delete, transcript, search with FTS and context cues, history CRUD; ms_to_time and highlight Jinja2 filters
- Templates: library.html (upload form, video cards with rename/delete), transcript.html (new), search.html (results with context, highlighted hit), history.html (re-run, delete)
- data/inbox/.gitkeep: inbox tracked in git (.gitignore already had the exception)
- Exit checks all pass: 3 samples import, renamed copy rejected, "rate" vs "strategy" test, phrase search test

### Pending
- Phase 2: local model (needs Arka's RAM/GPU/OS info)
- Stretch item not done: hints for related words

### Issues
- None. All 29 tests pass. All routes verified with TestClient.

### Decisions
- Jinja2 highlight filter uses markupsafe.escape before inserting mark tags (XSS-safe)
- fromjson filter added for speakers JSON field in templates
- Rename uses a details/summary popup (no JS required, pure HTML)

### State
- Tests: 29 passed / 0 failed (pytest 9.2.0, Python 3.12.6)
- Last commit: 3aea556 "docs: Phase 0 complete - update PLAN checkboxes and SESSION_LOG"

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
