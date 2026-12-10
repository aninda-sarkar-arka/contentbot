import re
from dataclasses import dataclass
from html.parser import HTMLParser


class _StripHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self._parts: list[str] = []

    def handle_data(self, data: str) -> None:
        self._parts.append(data)

    @classmethod
    def strip(cls, text: str) -> str:
        p = cls()
        p.feed(text)
        return "".join(p._parts)


@dataclass
class Cue:
    idx: int
    start_ms: int
    end_ms: int
    speaker: str
    text: str


_TS_RE = re.compile(
    r"(\d{1,2}):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d{1,2}):(\d{2}):(\d{2})[,.](\d{3})"
)
# Speaker: "Name: text" - name up to 40 chars, letters/digits/spaces/apostrophes/hyphens
_SPEAKER_RE = re.compile(r"^([A-Za-z][A-Za-z0-9 '\-]{0,39}):\s+(.+)$", re.DOTALL)


def _ms(h: str, m: str, s: str, ms: str) -> int:
    return int(h) * 3_600_000 + int(m) * 60_000 + int(s) * 1_000 + int(ms)


def parse(text: str) -> list[Cue]:
    # Strip BOM and normalise line endings
    text = text.lstrip("﻿")
    text = text.replace("\r\n", "\n").replace("\r", "\n")

    # Split on one or more blank lines
    blocks = re.split(r"\n{2,}", text.strip())

    cues: list[Cue] = []
    for block in blocks:
        lines = [ln for ln in block.splitlines() if ln.strip()]
        if not lines:
            continue

        # Find the timestamp line (may be preceded by a sequence number)
        ts_match = None
        ts_idx = -1
        for i, line in enumerate(lines):
            m = _TS_RE.search(line)
            if m:
                ts_match = m
                ts_idx = i
                break

        if ts_match is None:
            continue

        start_ms = _ms(*ts_match.group(1, 2, 3, 4))
        end_ms = _ms(*ts_match.group(5, 6, 7, 8))

        text_lines = lines[ts_idx + 1:]
        if not text_lines:
            continue

        raw = " ".join(_StripHTML.strip(ln) for ln in text_lines).strip()
        if not raw:
            continue

        speaker = ""
        sm = _SPEAKER_RE.match(raw)
        if sm:
            speaker = sm.group(1).strip()
            raw = sm.group(2).strip()

        cues.append(Cue(idx=0, start_ms=start_ms, end_ms=end_ms, speaker=speaker, text=raw))

    # Sort by start time and assign stable indices
    cues.sort(key=lambda c: c.start_ms)
    for i, c in enumerate(cues):
        c.idx = i

    return cues
