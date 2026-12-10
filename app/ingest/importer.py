import re
import uuid
from datetime import date
from pathlib import Path

import app.config as config
import app.db as db
from app.ingest.fingerprint import compute as fingerprint
from app.ingest.parser import parse

_DATE_RE = re.compile(r"(\d{4})[-_]?(\d{2})[-_]?(\d{2})")


def _guess_date(name: str) -> tuple[str, bool]:
    """Return (YYYY-MM-DD, guessed). guessed=True when no date found in filename."""
    m = _DATE_RE.search(name)
    if m:
        return f"{m.group(1)}-{m.group(2)}-{m.group(3)}", False
    return date.today().isoformat(), True


def import_content(name: str, text: str) -> dict:
    """Import SRT/VTT content given a filename and text.
    Returns {status, video_id, msg}. status: added | duplicate | failed.
    """
    cues = parse(text)
    if not cues:
        db.log_upload(name, "failed: no cues")
        return {"status": "failed", "video_id": None, "msg": "no cues parsed"}

    fp = fingerprint(cues)
    if fp:
        existing = db.find_video_by_fingerprint(fp)
        if existing:
            db.log_upload(name, f"duplicate:{existing['id']}")
            return {
                "status": "duplicate",
                "video_id": existing["id"],
                "msg": f"duplicate of \"{existing['original_file_name']}\"",
            }

    date_str, guessed = _guess_date(name)
    video_id = str(uuid.uuid4())
    title = Path(name).stem
    speakers = sorted({c.speaker for c in cues if c.speaker})

    db.add_video(
        id=video_id,
        original_file_name=name,
        title=title,
        date=date_str,
        guess_date=guessed,
        speakers=speakers,
        fingerprint=fp,
    )
    db.add_cues(video_id, cues)
    db.log_upload(name, f"added:{video_id}")

    if config.LLM_PROVIDER != "fake":
        _run_enrichment(video_id, name)

    return {"status": "added", "video_id": video_id, "msg": f"added {len(cues)} cues"}


def _run_enrichment(video_id: str, name: str) -> None:
    try:
        from app.ingest.enricher import enrich_video
        from app.knowledge.sorter import sort_video
        enrich_video(video_id)
        sort_video(video_id)
    except Exception as e:
        db.log_upload(name, f"enrichment_failed:{e}")


def import_file(path: Path) -> dict:
    """Read a file from disk and import it. Uses utf-8-sig to auto-strip BOM."""
    text = path.read_text(encoding="utf-8-sig")
    return import_content(path.name, text)
