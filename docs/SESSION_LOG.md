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
