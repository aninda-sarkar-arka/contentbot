# Reference: the old artifact

Read-only. This is the first version of Content Bot, which ran inside a Claude artifact. It is here so the logic and prompts can be ported to Python.

Do not copy any of it into the app. It calls Claude's page runtime (`window.claude`) and its database, which do not exist here. Port the ideas, the rules and the prompts.

## What is here

- `artifact-final/index.html`: the complete finished page (HTML, CSS and JavaScript, no data). It is the only place for the parts that are not in the modules below: the upload log (`addLog`), naming a video from its content, the voice and history tabs, and the screens themselves.
- `artifact-modules/`: the same code, split by feature.

| File | What it holds | Port to | Phase |
|---|---|---|---|
| `library.js` | Duplicate fingerprint, removing repeated copies (the first saved stays), "added" versus "posted" date wording, adding files and the staging screen | `app/ingest/` | 1 |
| `memory.js` | Tokenizer with stems, positional index, whole-word and phrase search, ranking (exact form first), related-word hints, names memory for misheard names | `app/search/`, names table | 1 and 2 |
| `recent.js` | Last 10 searches and asks, per person, a repeated query moves to the top | history table | 1 and 4 |
| `knowledge.js` | The topic sort prompt (3 steps: topic passages with filler skipped, notes by kind, audience Q and A), per-topic brief rules, citation format, sort queue | `app/knowledge/` | 2 and 3 |
| `qa.js` | Showing audience question and answer pairs, setting who answered | `app/web/` | 2 |
| `decisions.js` | Meeting-rule extraction, contradiction detection, resolve flow | `app/decisions/` | 3 |

## Notes

- Q and A detection is step 3 of the sort prompt in `knowledge.js`, not in `qa.js`.
- The note kinds the old sort used: position, advice, fact, figure, example, question, cta. Filler (greetings, names, hesitations, thanks, small talk) went under a hidden "Skip" topic, and "Q&A", "Questions" and "Overview" were never allowed as topic names.
- A citation was `videoId:firstLine-lastLine`, and the words always came from the stored subtitles.
- The prompts name the company and the founder. In the new app those come from config.
- The prompts were written for Claude. Small local models need shorter prompts and smaller steps.
- None of this was ever tested against a live model, only a simulated one.
