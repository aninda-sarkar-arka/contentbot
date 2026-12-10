"""Fetch a YouTube video's transcript and import it into the library.

Usage:
    python -m app.fetch.cli <youtube_url> [<youtube_url> ...]

The transcript lands in data/inbox/ and is then imported into the library.
Set CB_INBOX_PATH to use a different inbox folder.
"""

import sys
from pathlib import Path


def fetch_and_import(url: str) -> None:
    import app.config as config
    from app.db import init_db
    from app.fetch.youtube import fetch_youtube
    from app.ingest.importer import import_file

    print(f"Fetching: {url}")
    result = fetch_youtube(url, config.INBOX_PATH)

    if not result["ok"]:
        print(f"  Error: {result['error']}")
        return

    srt_path = Path(result["file"])
    print(f"  Downloaded via {result['method']}: {srt_path.name}")

    imp = import_file(srt_path)
    status = imp["status"]
    if status == "added":
        print(f"  Imported: {imp['msg']}")
    elif status == "duplicate":
        print(f"  Duplicate: {imp['msg']}")
    else:
        print(f"  Failed: {imp['msg']}")


def main() -> None:
    args = [a for a in sys.argv[1:] if not a.startswith("-")]
    if not args:
        print(__doc__)
        sys.exit(1)

    from app.db import init_db
    init_db()

    for url in args:
        fetch_and_import(url)


if __name__ == "__main__":
    main()
