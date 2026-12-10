from pathlib import Path

import app.config as config
import app.db as db
from app.ingest.importer import import_file


def run_inbox() -> None:
    db.init_db()
    inbox = Path(config.INBOX_PATH)
    if not inbox.exists():
        print(f"Inbox not found: {inbox}")
        return

    files = sorted(f for f in inbox.iterdir() if f.suffix.lower() in (".srt", ".vtt"))
    if not files:
        print("No SRT/VTT files in inbox.")
        return

    added = dupes = failed = 0
    for f in files:
        result = import_file(f)
        status = result["status"]
        msg = result["msg"]
        print(f"{f.name}: {status} - {msg}")
        if status == "added":
            added += 1
        elif status == "duplicate":
            dupes += 1
        else:
            failed += 1

    print(f"\nDone: {added} added, {dupes} duplicate, {failed} failed.")


if __name__ == "__main__":
    run_inbox()
