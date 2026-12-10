VOICE_CATS = frozenset(("voice", "persona"))


def get_latest() -> dict:
    """Return current profile text and the latest version row (or None)."""
    import app.db as db
    row = db.get_latest_voice_profile()
    return {
        "text": row["profile_text"] if row else "",
        "version": dict(row) if row else None,
    }


def save_version(profile_text: str, change_note: str, source_video_id=None) -> str:
    import app.db as db
    return db.add_voice_version(profile_text, change_note, source_video_id)


def should_snapshot(cat: str) -> bool:
    return cat in VOICE_CATS


def diff_lines(a: str, b: str) -> list[dict]:
    """LCS-based line diff between two texts. Returns list of {"sign": +/-, "text": str}."""
    x = [l.strip() for l in str(a or "").split("\n") if l.strip()]
    y = [l.strip() for l in str(b or "").split("\n") if l.strip()]
    n, m = len(x), len(y)
    # Build LCS table
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            if x[i] == y[j]:
                dp[i][j] = dp[i + 1][j + 1] + 1
            else:
                dp[i][j] = max(dp[i + 1][j], dp[i][j + 1])
    result: list[dict] = []
    i, j = 0, 0
    while i < n or j < m:
        if i < n and j < m and x[i] == y[j]:
            i += 1
            j += 1
        elif j >= m or (i < n and dp[i + 1][j] >= dp[i][j + 1]):
            result.append({"sign": "-", "text": x[i]})
            i += 1
        else:
            result.append({"sign": "+", "text": y[j]})
            j += 1
    return result
