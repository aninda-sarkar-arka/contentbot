import re


def build_fts_query(raw: str) -> str:
    """Convert a user query string to an FTS5 MATCH expression.

    Quoted substrings become phrase searches; unquoted words are ANDed.
    Returns '' for a blank query.
    """
    raw = raw.strip()
    if not raw:
        return ""

    tokens: list[str] = []
    pos = 0
    for m in re.finditer(r'"([^"]+)"', raw):
        before = raw[pos : m.start()].strip()
        for word in before.split():
            tokens.append(f'"{word}"')
        phrase = m.group(1).strip()
        if phrase:
            tokens.append(f'"{phrase}"')
        pos = m.end()
    for word in raw[pos:].split():
        tokens.append(f'"{word}"')

    return " AND ".join(tokens) if tokens else ""


def extract_query_words(raw: str) -> list[str]:
    """Return every individual word from the query (quotes stripped, lowercased)."""
    return [w.lower() for w in re.findall(r"\w+", raw)]


def exact_rank(text: str, words: list[str]) -> int:
    """0 if any query word appears as an exact whole-word match, 1 otherwise.

    Lower is better: exact hits rank above stem-only hits from the porter tokenizer.
    """
    if not words:
        return 0
    t = text.lower()
    for word in words:
        if re.search(rf"\b{re.escape(word)}\b", t):
            return 0
    return 1
