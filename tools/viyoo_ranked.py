"""Read consecutive labelled fields from ranked ordinary-text blocks, never across blanks."""

import re
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256

from viyoo_passages import Span


@dataclass(frozen=True)
class Entry:
    digest: str
    title: Span
    fields: tuple[tuple[Span, Span], ...]


_TITLE = re.compile(r"#[1-9]\d{0,2}:\s+\S.{2,200}")
_LABEL = re.compile(r"[^\W\d_][\w ()/-]{1,60}:")
_LINE = re.compile(r"[^\r\n\u2028\u2029]+")
_GAP = re.compile(r"(?:\r\n|\n|\r)")


def ranked(text):
    """Decline partial records, duplicate titles/keys, adjoining prose and nested ranks."""
    if len(text) > 3_000_000:
        return []
    lines = []
    for m in _LINE.finditer(text):
        if len(lines) >= 20000:
            return []
        raw = m.group()
        if not raw.strip():
            continue
        lines.append(Span(m.start(), m.end(), raw))
    counts = Counter(s.text.casefold().strip() for s in lines)
    digest = sha256(text.encode()).hexdigest()
    entries = []
    for i, title in enumerate(lines):
        if not _TITLE.fullmatch(title.text) or counts[title.text.casefold()] != 1:
            continue
        end = i + 1
        while (
            end < len(lines)
            and _GAP.fullmatch(text[lines[end - 1].end : lines[end].start])
            and end - i <= 17
        ):
            end += 1
        tail = lines[i + 1 : end]
        if not 4 <= len(tail) <= 16 or len(tail) % 2:
            continue
        pairs = tuple(zip(tail[::2], tail[1::2]))
        if len({k.text.casefold() for k, v in pairs}) != len(pairs):
            continue
        if not all(
            _LABEL.fullmatch(k.text)
            and 0 < len(v.text) <= 100
            and v.text == v.text.strip()
            and not re.search(r"[:#|\t…]|\.\.\.", v.text)
            for k, v in pairs
        ):
            continue
        entries.append(Entry(digest, title, pairs))
    return entries
