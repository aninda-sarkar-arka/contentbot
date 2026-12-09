# Instructions for any coding agent working on this project

Content Bot: a local library of a founder's video subtitles with search, topics, decisions, voice history and an Ask chat. Read `README.md` for the short version.

## Start of every session

1. Read the newest entry in `docs/SESSION_LOG.md`. It says what is done, what is pending and what went wrong last time.
2. Read the status table in `docs/PLAN.md`. Work on the current phase only.
3. Read `docs/DESIGN.md` when you need to know why something is the way it is. Do not contradict it. If it is wrong, say so and propose the change; do not quietly diverge.
4. If the design status says DRAFT, do not build product code. Ask Arka to approve it first.

## End of every session (and after each meaningful chunk of work)

1. Append an entry to the top of `docs/SESSION_LOG.md` using its template: Done, Pending, Issues, Decisions, State.
2. Update the checkboxes and status table in `docs/PLAN.md`.
3. Run `pytest`. Write the real result in the log. Never write "passing" if you did not run it.
4. Commit. Message says what changed and why.

Write issues honestly, including things that failed and what you tried. A log that only says good news is useless to the next session.

## Rules that never bend

- Quotes are exact. Anything shown as something the founder said must be printed from the stored text of a stored line, never from model output. Models return line IDs.
- No real PPP data in the repo. `data/` is gitignored. Use files in `samples/` for tests and demos.
- Only `app/db.py` talks to the database. Only `app/llm/` talks to a model.
- No paid APIs. No Docker. Everything must work on a normal PC with free tools.
- Phases 0 and 1 must work with no model installed and no internet.
- `reference/` is read-only. Port logic from it; do not copy it in. It is JavaScript written for Claude's page runtime.
- Never use em dashes in anything you write (code comments, docs, UI text, commit messages). Use a comma, a colon or a hyphen.
- Keep edits subtle when changing the look. Do not restyle screens that were not asked about.

## How to work

- One phase at a time. Write a short task list for the phase at the bottom of its section in `docs/PLAN.md` before starting it.
- Test first for logic that can silently go wrong: parsing, duplicate detection, search matching, the verbatim check.
- Small commits. Keep the app runnable at the end of each one.
- Ask Arka before: adding a dependency that needs a paid service, changing the data model after Phase 1, deleting data, or anything that sends data off the PC.
- When you are unsure what Arka wants, say what you would do and why, and ask.

## Commands

```
python -m venv venv
venv\Scripts\activate          # Windows
source venv/bin/activate       # Mac / Linux
pip install -r requirements.txt
uvicorn app.main:app --reload   # run the app (http://localhost:8000)
pytest                          # run tests
python -m app.ingest.cli        # import inbox (Phase 1)
```

Environment variables (all optional, see app/config.py):
- CB_DB_PATH: path to the SQLite file (default: data/content.db)
- CB_INBOX_PATH: inbox folder (default: data/inbox)
- CB_ORG: organisation name used in prompts (default: Prime Pursuit Properties)
- CB_FOUNDER: founder name used in prompts (default: Shabab)
- CB_LLM_PROVIDER: ollama, gemini, or fake (default: fake)
- CB_LLM_MODEL: Ollama model tag (default: llama3.2:3b)
