def retrieve(query: str, limit: int = 20) -> list[dict]:
    """Return matching cue dicts from the library using FTS search."""
    import app.db as db
    rows = db.search_cues(query, limit=limit)
    return [dict(r) for r in rows]
