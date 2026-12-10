import hashlib

_MIN_CHARS = 20


def compute(cues) -> str:
    """Return SHA-256 of normalised cue text, or '' if content is too short.

    The parser already strips HTML and speaker labels, so we just lowercase
    and collapse whitespace to produce a stable fingerprint regardless of
    export format or file name.
    """
    parts = []
    for c in cues:
        t = c.text.lower()
        t = " ".join(t.split())
        if t:
            parts.append(t)
    combined = " ".join(parts)
    if len(combined) < _MIN_CHARS:
        return ""
    return hashlib.sha256(combined.encode()).hexdigest()
