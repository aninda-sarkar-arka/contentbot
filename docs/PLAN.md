# Content Bot: phase plan

Read `DESIGN.md` for the why. Read the latest entry in `SESSION_LOG.md` for where we are.

Rules for using this file
- Work one phase at a time, in order. A phase is done only when every exit check passes and `pytest` is green.
- Tick boxes as you go: `[ ]` not started, `[~]` in progress, `[x]` done, `[!]` blocked (say why in the session log).
- If a phase needs to change, edit it here and say why in the session log. Do not quietly build something that is not in this file.
- This file is phase-level. Before starting a phase, write a short task list for it at the bottom of that phase's section.

## Status

| Phase | Name | Status | Needs from Arka |
|---|---|---|---|
| 0 | Skeleton | done | - |
| 1 | Library and search, no AI | done | nothing |
| 2 | Local model: titles, topics, names | done | - |
| 3 | Knowledge, decisions, voice history | done | nothing |
| 4 | Ask | done | nothing |
| 5 | Auto-fetch new videos | done | nothing |
| 6 | Optional extras | not started | decision on each |

## Phase 0: skeleton (about 1 session)

- [x] Folder layout from DESIGN section 5, `requirements.txt`, virtual environment steps in README
- [x] FastAPI app that serves a home page with the tab bar and light and dark theme
- [x] `app/db.py` with schema creation and simple migrations
- [x] `pytest` runs with one passing test
- [x] `git init`, first commit
- [x] Update AGENTS.md "Commands" with the real run and test commands

Exit: `uvicorn app.main:app` shows the empty app, `pytest` passes, a fresh clone follows the README and works.

### Phase 0 task list
1. [x] Approve DESIGN.md and update status line
2. [x] Write this task list in PLAN.md
3. [x] Create folder layout (app/, tests/) and package init files
4. [x] Write requirements.txt and pyproject.toml
5. [x] Write app/config.py, app/db.py, app/schema.sql
6. [x] Write app/main.py with home redirect and 7 tab routes
7. [x] Write app/web/templates/base.html and 7 tab templates
8. [x] Write app/web/static/style.css (violet accent, light/dark, system font fallbacks)
9. [x] Write tests/test_smoke.py (lifecycle + all tabs return 200)
10. [x] Update README Quick start and AGENTS.md Commands
11. [x] git init, run pytest, first commit

## Phase 1: library and search, no AI (2 to 3 sessions)

- [x] SRT parser with all edge cases in DESIGN section 5, with tests
- [x] Fingerprint duplicate check, upload log
- [x] Import from `data/inbox/` (a command) and by upload on the Library page
- [x] Library page: video list with title, speakers, date, original file name, line count; rename; delete; full transcript view
- [x] FTS5 index and search: whole word, stems, quoted phrase, exact-form first
- [x] Search page: results with speaker, timestamp, video, date, context lines, link into the transcript
- [x] History: last 10 searches, click to re-run, remove one
- [ ] Hints for related words (stretch)

Exit checks
- The three files in `samples/` import; a renamed copy of one is rejected as a duplicate.
- Searching `rate` does not return a line that only contains `strategy`.
- Searching a quoted phrase returns only lines containing that phrase.
- The app works with no model installed and no internet.

### Phase 1 task list
1. [x] Add guess_date to schema.sql; migration in db.py for existing DBs
2. [x] tests/conftest.py: proper tmp_path DB fixture
3. [x] tests/test_parser.py: CRLF, BOM, multiline, HTML, speaker, VTT dot, out-of-order
4. [x] tests/test_fingerprint.py: same content = same hash, too short = empty
5. [x] tests/test_search.py: "rate" not in "strategy", phrase search, stem matching
6. [x] app/ingest/parser.py: SRT/VTT parser (all edge cases)
7. [x] app/ingest/fingerprint.py: SHA-256 of normalised text
8. [x] app/ingest/importer.py: parse + fingerprint + DB write; date from filename
9. [x] app/ingest/cli.py: scan data/inbox/, import each file
10. [x] app/search/fts.py: query builder, exact-form rank key
11. [x] app/db.py: add_video, add_cues, list_videos, get_video, get_cues, delete_video, rename_video, find_by_fingerprint, search_cues, upsert_history, list_history, delete_history, log_upload
12. [x] app/main.py: upload, rename, delete, transcript, search with FTS, history CRUD; ms_to_time filter
13. [x] Templates: library.html (list + upload), transcript.html, search.html (results + context), history.html
14. [x] data/inbox/.gitkeep so inbox is tracked
15. [x] Run all pytest + exit checks; commit

## Phase 2: local model (2 to 3 sessions)

Needs Arka's RAM, GPU, OS to choose the model.

- [x] `llm/` provider interface with `ollama` and `fake`; a `doctor` command that says whether Ollama is running and the model is installed
- [x] Per video: title, short summary, speakers
- [x] Topic sort: lines to topics by line ID, filler left out, validated, retried once
- [x] Q and A detection: audience question followed by founder's answer (a step of the same sort pass, see DESIGN)
- [x] Names memory: misheard names (Loch heard as Lodge) fixed in titles and summaries, never in the stored lines
- [x] Prompts shortened and chunked for small models; record which model and size worked in the session log

Exit: importing a new file produces a title, summary, topics and Q and A, all citing line IDs that exist; a bad model reply is retried and then fails cleanly without corrupting the library.

### Phase 2 task list (hardware: i5-1135G7, 8 GB RAM, Intel Iris Xe; model: llama3.2:3b)
1. [x] Record hardware/model choice; note Ollama not yet installed
2. [x] app/llm/__init__.py + provider.py: LLMProvider ABC, LLMError, extract_json(), get_provider() factory, 2-retry wrapper
3. [x] app/llm/fake.py: FakeProvider with scripted response queue; default title/sort guesses from context
4. [x] app/llm/ollama_provider.py: httpx POST to localhost:11434/api/generate with format:json
5. [x] app/llm/doctor.py: check Ollama running + model in tag list; `python -m app.llm.doctor`
6. [x] tests/test_llm.py: FakeProvider, retry on bad response, max retries raises LLMError, extract_json
7. [x] app/db.py: update_video_summary, list_names, ensure_topic, add_cue_topic, clear_video_topics, clear_video_qa, add_qa, get_topics, get_topic_cues
8. [x] app/ingest/enricher.py: title+summary from first 60 lines; apply names corrections from DB
9. [x] tests/test_enricher.py: title saved, summary saved, LLM failure leaves title unchanged
10. [x] app/knowledge/__init__.py + sorter.py: SORT_RULES prompt, 300-line chunks, validate line IDs, 1 retry, save topics and Q&A
11. [x] tests/test_sorter.py: topics created, Q&A detected, out-of-range lines ignored, re-sort clears old data
12. [x] app/ingest/importer.py: call enrich_video+sort_video after import when LLM_PROVIDER != fake
13. [x] app/main.py: GET /knowledge with real topic data; POST /library/{id}/enrich
14. [x] app/web/templates/knowledge.html: topic cards with cue counts
15. [x] pytest (all pass with fake provider); note Ollama install steps in SESSION_LOG; commit

## Phase 3: knowledge, decisions, voice history (2 to 3 sessions)

- [x] Knowledge tabs: one per topic, with the lines, timeline, and a brief that cites lines
- [x] Decisions: extraction from meeting files, contradiction cards with keep new, keep old, keep both
- [x] Voice: profile versions with change notes, history view
- [x] Meeting files update the voice profile when tone changes

Exit: a second meeting file with a changed rule raises a contradiction card; the voice page shows both versions.

### Phase 3 task list

1. [x] Schema migration v3: add subject, cat, who, clash, replaced_by, why, note, source_quote to decisions table
2. [x] app/db.py: add_decision, get_decision, list_decisions, update_decision, delete_decision, list_pending; add_voice_version, list_voice_versions, get_latest_voice_profile, update_topic_brief
3. [x] app/decisions/__init__.py + extractor.py: shortened MEETING_RULES prompt, extract_decisions(cues, date, existing, provider)
4. [x] tests/test_decisions.py: extraction finds rules, conflict tagged, out-of-range lines clamped, LLM failure returns ok=False
5. [x] app/knowledge/briefer.py: brief generation for a topic using LLM
6. [x] app/voice/__init__.py + profile.py: save_version, list_versions, get_latest, diff_lines
7. [x] tests/test_voice.py: save version, list versions, get_latest, diff_lines
8. [x] app/main.py: GET /knowledge/{id}, POST /knowledge/{id}/brief, GET /decisions, POST /decisions/extract, POST /decisions/save, POST /decisions/{id}/toggle, POST /decisions/{id}/delete, POST /decisions/{id}/settle, GET /voice, POST /voice/save
9. [x] app/web/templates/knowledge.html: topic cards link to detail page
10. [x] app/web/templates/knowledge_topic.html: cue lines for a topic, brief, generate-brief button
11. [x] app/web/templates/decisions.html: pending cards, decisions in force by category, meeting upload, manual entry
12. [x] app/web/templates/decisions_review.html: review form with per-item checkboxes, conflict resolution
13. [x] app/web/templates/voice.html: profile editor, version history with diff, restore button
14. [x] pytest (all pass); update SESSION_LOG; commit

## Phase 4: Ask (1 to 2 sessions)

- [x] Retrieval of matching real lines
- [x] Prompt from voice profile, active decisions, example lines
- [x] Draft plus citations; verbatim check strips or flags made-up quotes
- [x] Modes: reel idea, written post
- [x] History: last 10 asks with saved answers, show or hide, ask again, remove

Exit: asking for a reel idea returns a draft whose every cited line exists and prints exactly as stored; a test proves a fabricated quote is caught.

### Phase 4 task list

1. [x] app/ask/__init__.py + retriever.py: FTS retrieval wrapping db.search_cues
2. [x] app/ask/drafter.py: ASK_SYSTEM prompt, draft(), check_verbatim() (flags quoted text not in retrieved lines)
3. [x] app/db.py: get_cues_by_ids
4. [x] tests/test_ask.py: check_verbatim flags fabricated, passes real quote, no quotes ok; draft returns draft+line_ids; history stored
5. [x] app/main.py: GET /ask (shows form + result by result_id + history), POST /ask (retrieve, draft, store, redirect)
6. [x] app/web/templates/ask.html: request form (mode selector), result with draft and cited lines, flagged-quote warning, history list
7. [x] pytest (all pass); update SESSION_LOG; commit

## Phase 5: auto-fetch (2 sessions)

- [x] Separate worker command, not part of the web app
- [x] YouTube: captions where available through yt-dlp, otherwise audio and local transcription with faster-whisper
- [x] Output lands in the inbox and goes through the normal import
- [ ] Instagram and Facebook stay manual unless a safe route is found

Exit: giving it a channel or video link adds the transcript to the library without manual steps.

### Phase 5 task list

1. [x] Add yt-dlp to requirements.txt; note faster-whisper as optional soft dependency
2. [x] app/fetch/__init__.py + youtube.py: download_captions, download_audio, fetch_youtube(url, inbox_path)
3. [x] app/fetch/transcriber.py: transcribe(audio_path, output_dir) - soft import of faster-whisper
4. [x] app/fetch/cli.py: python -m app.fetch.cli [url] - download + import + report
5. [x] tests/test_fetch.py: captions downloaded and copied to inbox, no-captions path returns error without whisper, full import pipeline smoke test
6. [x] app/main.py: POST /library/fetch (convenience route for the UI)
7. [x] app/web/templates/library.html: add Fetch from YouTube URL input
8. [x] pytest (all pass); update SESSION_LOG; commit

## Phase 6: optional extras (decide one at a time)

- [ ] Meaning search with a free local embedding model
- [ ] Postgres or Turso swap behind `db.py`, and hosting through a free tunnel
- [ ] Fine-tuning, only if retrieval drafts are not good enough
- [ ] Docker, only if hosting needs it
