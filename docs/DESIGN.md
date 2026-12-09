# Content Bot: design

Status: APPROVED on 2026-12-09.
Written: 2026-12-09

## 1. What this is and why

Content Bot is a local, searchable library of a founder's video subtitles (SRT files). It keeps the exact words, the timeline, the posting date and the speaker of every line, sorts the lines into topics, tracks content decisions made in meetings, and writes reel and post ideas in the founder's own voice using his real lines.

The first version was built as a Claude artifact for Prime Pursuit Properties (PPP), an Australian buyer's agency, using videos of its founder, Shabab Mortuza. It only works inside claude.ai, because its storage and its Ask feature come from Claude's page runtime. This project rebuilds it as a standalone app that runs on one PC, for free, in VS Code.

Why standalone: there is no money for a paid LLM API, the code should be owned and readable, and the tool should keep working without any one platform.

Arka built the original and has left PPP. This project is his own to run, extend and show. Anything that touches PPP's real data needs Shabab's permission (see section 8).

### What it must do (the original vision, kept)

1. Hold every video's SRT: exact words, timestamps, posting date, who is speaking.
2. Search any word or phrase and return the exact lines with timestamps.
3. Knowledge base: sort lines into topics (SMSF, equity, politics, testimonials and so on). Each topic has a summary with cited lines so every claim can be traced to a video and a time.
4. Decisions tab: rules taken from meeting transcripts, with automatic contradiction detection (for example "reels around 1 minute" against a later "around 45 seconds").
5. Voice history: the tone, persona and style guide as versions over time, so earlier versions can be looked back at.
6. Ask: a chat that writes reel ideas and posts in the founder's voice, built from his real lines, with citations.
7. History: the last 10 questions (with answers) and last 10 searches.
8. Later: pull new videos automatically.

## 2. Goals, non-goals, anti-goals

Goals
- Quotes are always exact. The app prints stored words, never words a model typed.
- Whole-word search that understands word forms: "rate" finds rate, rates, rating, but never "strategy".
- Works fully with no AI (Phase 1), so it is useful before any model is installed.
- Free to run. Normal Windows or Mac PC. No account, no paid API.
- Clean, readable code that a new person can extend.

Non-goals (for now)
- Training or fine-tuning a model. Voice comes from retrieval. Fine-tuning is only a later option (Phase 6) if drafts are not good enough.
- Instagram and Facebook auto-fetch. That path is fragile and may breach their terms. Manual SRT upload stays.
- Hosting, user accounts, team access. It runs on one PC.
- Deploying to Vercel. We keep the design portable (section 5) but do not build for it.

Anti-goals (a failure even if it technically works)
- A fabricated quote shown as if the founder said it.
- Real PPP videos or transcripts committed to the repo or shared without Shabab's permission.
- Needing a paid API, Docker, or an always-on server to use it.
- A model's guess presented as fact (summaries and topics are labelled as generated, and cite lines).

## 3. Constraints

- Python 3.11 or newer. Free tools only.
- Runs locally. The only network use after setup is downloading models and (Phase 5) fetching videos.
- Hardware is unknown (RAM, GPU, Windows or Mac). Phases 0 and 1 must not depend on it. The model size for Phase 2 is chosen once Arka tells us.
- Small local models are weaker than Claude: bad at long inputs, at JSON, and at imitating a voice. The design has to assume this (chunking, validation, retries, citations checked in code).

## 4. Approaches considered

A. Clean rewrite in stages (CHOSEN by Arka, 2026-12-09). New Python project on FastAPI and SQLite. Port the proven logic from the old modules, rebuild the screens in the same look. Slowest, but the cleanest code.

B. Move the existing page across. Keep the old HTML and JS and put a local server behind it in place of Claude's runtime. Fastest, all features at once. Rejected: the old code is a pile of generated patch scripts, and search would stay in the browser instead of the database.

Staging: Phase 1 ships search and library with no AI. The model arrives in Phase 2. Each phase leaves the app working.

## 5. Architecture

```
content-bot/
  app/
    main.py        FastAPI app and routes
    config.py      settings from environment variables and config file
    db.py          the ONLY module that talks to the database
    schema.sql     tables, FTS index, migrations
    ingest/        SRT parser, fingerprint, inbox import, date and speaker rules
    search/        query parsing, FTS5 search, ranking, context lines
    knowledge/     topic sort, per-topic briefs            (Phase 2-3)
    decisions/     rule extraction, contradiction check    (Phase 3)
    voice/         voice profile versions                  (Phase 3)
    ask/           retrieval, prompts, citation check      (Phase 4)
    llm/           provider interface: ollama, gemini, fake
    web/           templates and static files
  tests/
  data/            gitignored: the SQLite file and the inbox folder
  samples/         three fake SRTs for tests and demos
  reference/       the old artifact modules, read-only
  docs/
```

Portability rules (so a later move to a server is easy):
- All database access goes through `app/db.py`. Nothing else imports sqlite3. A later swap to Postgres or Turso touches one module.
- All model calls go through `app/llm/`. Provider is chosen by an environment variable.
- The web app writes nothing to local disk except through `db.py`. Ingestion and (later) transcription run as a separate command, not inside the web request.
- All settings come from environment variables or one config file. No hard-coded paths.
- Organisation and founder names live in config, not in code, so the old PPP-specific prompts become templates.

### Data model

| Table | Holds |
|---|---|
| videos | id, original_file_name, title, summary, date, platform, speakers, fingerprint, added_at |
| cues | id, video_id, idx, start_ms, end_ms, speaker, text |
| cues_fts | FTS5 index over cues.text (porter stemmer, unicode61, diacritics removed) |
| topics | id, name, brief, brief_updated_at |
| cue_topics | cue_id, topic_id (a line can sit in several topics) |
| qa | video_id, question cue ids, answer cue ids (audience asked, founder answered) |
| decisions | id, text, attribute, value, source_video_id, source_cue_ids, date, status (active, superseded, resolved) |
| voice_versions | id, created_at, source_video_id, profile text, change note |
| names | heard spelling, correct name, notes (for misheard names such as Loch heard as Lodge) |
| history | kind (search or ask), query, answer, created_at (last 10 per kind kept) |
| upload_log | file name, result (added, duplicate, failed), when |

### Search

- FTS5 with `tokenize='porter unicode61 remove_diacritics 2'`. Matching is by whole token after stemming, so "rate" and "rates" match but "strategy" does not.
- Quoted text is a phrase search. Several unquoted words mean all words present.
- Ranking: exact-form hits above stem-only hits, then bm25. Porter over-stems some words (for example universe and university can collide), so the exact-form-first rule is what keeps results honest. Add a test for this.
- Every result shows the line, speaker, timestamp, video title, date and a few surrounding lines, and links to the video's full transcript at that point.
- Related-words hints (similar spellings, words that often appear with the term) are Phase 1 stretch, ported from `reference/artifact-modules/memory.js`.

### Verbatim integrity (carried over, non-negotiable)

When a model is involved, it returns line IDs and its own prose, never quotes. The app prints the stored text for each ID. If generated prose contains quotation marks, a check compares them to stored lines and strips or flags any that do not match exactly. This has a test.

### Ingestion

- Parser handles: CRLF and LF, BOM, multi-line cues, HTML tags like `<i>`, cues with no speaker label, timestamps with comma or dot, out-of-order or overlapping cues.
- Speaker: a leading `Name:` is the speaker. Other lines have no speaker. The video's "who is in it" list comes from these.
- Duplicate check: fingerprint is a hash of the normalised text of all cues (lower case, whitespace collapsed, speaker labels and tags removed). A renamed or re-exported copy is still caught. The second copy is skipped and reported in the upload log.
- Date (calls made by the planner, change if wrong): the date in the file name if it has one (YYYY-MM-DD or YYYYMMDD), otherwise the date the file was added. Editable afterwards. The original file name is always kept, because names like `20261124150000111.srt` mean nothing.
- Title: Phase 1 uses the file name and a manual rename. From Phase 2 the model proposes a title and summary from the content.
- Filler lines (greetings, names, "uh") stay searchable but are left out of topics and Ask. They do not get a topic of their own.

### Topic sort (Phase 2, ported from the old rules)

One pass per video, in small steps for small models: (1) cut the transcript into topic passages by line number, skipping filler; (2) write one note per idea with its first and last line, each note tagged position, advice, fact, figure, example, question or cta; (3) find audience questions that get an answer (the question block and the answer block, by line number). Topic names are short and reused across videos; "Q&A", "Questions" and "Overview" are never topic names. Every reference is a line number checked against the stored cues. See `reference/artifact-modules/knowledge.js` for the full prompt.

### Model layer

- Interface: `generate(system, prompt, schema=None)`. Providers: `ollama` (default), `gemini` (optional, off by default, shows a warning that free-tier data may be used by Google), `fake` (tests).
- Long transcripts are cut into chunks that fit the model. Output is asked as JSON with line numbers, validated, and retried once on failure.
- The old prompts in `reference/artifact-modules/` are tuned for Claude. Expect to shorten them and split big jobs into small steps for 4B to 8B models.

### Ask (voice by retrieval)

1. Retrieve the founder's real lines that match the request (FTS first, optional meaning search later).
2. Build a prompt: latest voice profile, decisions currently active (so a drafted reel respects "keep it under 45 seconds"), and the matched lines as examples.
3. Model returns a draft plus the line IDs it used. The app shows the draft with citations, then the verbatim lines with video, time and date.
4. Save to history. Copy button for the draft.

### Decisions and contradictions

Extract rules from meeting-type files (who decided what about format, length, tone, words, schedule, audience, calls to action). A new decision is compared with active ones on the same attribute. Different value on the same attribute means a contradiction card: keep new, keep old, or keep both. Port the logic from `reference/artifact-modules/decisions.js`.

### Screens

Tabs: Library, Search, Knowledge, Decisions, Voice, Ask, History. Look: simple and a little futuristic. Sora for headings, IBM Plex Sans and Mono for text, violet accent, light and dark themes, minimise and back buttons on panels. Server-rendered Jinja2 templates with a little plain JavaScript. No Node, no build step. Font files shipped locally, with system fonts as the fallback. (Builder's call.)

### Testing

pytest. The `fake` model provider for anything involving a model. Must-have tests: parser edge cases, duplicate detection on a renamed copy, "rate" does not match "strategy", exact-form ranking, verbatim check strips a made-up quote, history keeps only 10.

## 6. Decisions already made

- Approach A, clean rewrite, staged. (Arka, 2026-12-09)
- Stack: Python, FastAPI, SQLite with FTS5, Ollama for the local model. (Proposed by Claude, accepted by Arka, 2026-12-09)
- Voice by retrieval, no training for now.
- Starts with sample data only.

## 7. Left to the builder

Directory and module names inside `app/`, exact schema column types, template layout, CSS details, how the inbox is watched (poll or file events), pip versus uv (default: plain venv and requirements.txt, since it is simplest on Windows).

## 8. Open items

- Arka's PC: RAM, GPU or not, Windows or Mac, Python version. Needed before Phase 2 to pick the model.
- Permission from Shabab: (a) to load the real 38 videos into this project, (b) to show the project publicly or in a portfolio. The old modules were written for PPP, so ask about those too.
- Keep the Gemini fallback or drop it. Default: keep, off.
- Export of the 38 videos from the old artifact library is not done. Needs a separate session and the permission above.
