"""Read-only index of simple numeric label/value runs in ordinary text."""

import re
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256

from viyoo_passages import Span


@dataclass(frozen=True)
class FieldRun:
    digest: str
    fields: tuple[tuple[Span, Span], ...]
    repeated: tuple[Span, ...]


_LINE = re.compile(r"[^\r\n]+")
_BREAK = re.compile(r"(?:\r?\n){2}")
_LABEL = re.compile(r"[^\W\d_][^\W_]*(?: [^\W_]+){0,5}")
_NUMBER = re.compile(
    r"(?:[$€£])?(?:0|[1-9][0-9]{0,8}|[1-9][0-9]{0,2}(?:,[0-9]{3}){1,2})(?:\.[0-9]{1,4})?%?"
)


def numeric_runs(text):
    """Return literal spans only. Units, qualifications and subjects belong to callers."""
    if not text or len(text) > 3_000_000:
        return []
    lines = []
    for m in _LINE.finditer(text):
        if len(lines) >= 20000:
            return []
        lines.append(Span(m.start(), m.end(), m.group()))
    counts = Counter(
        " ".join(x.text.split()).casefold() for x in lines if len(x.text) <= 60
    )
    digest = sha256(text.encode()).hexdigest()
    result = []
    pairs = []

    def flush():
        if 2 <= len(pairs) <= 16 and len({k.text.casefold() for k, _ in pairs}) == len(
            pairs
        ):
            repeated = tuple(k for k, _ in pairs if counts[k.text.casefold()] > 1)
            result.append(FieldRun(digest, tuple(pairs), repeated))
        pairs.clear()

    def adjacent(a, b):
        return _BREAK.fullmatch(text[a.end : b.start])

    for k, v in zip(lines, lines[1:]):
        if not (
            len(k.text) <= 60
            and _LABEL.fullmatch(k.text)
            and adjacent(k, v)
            and _NUMBER.fullmatch(v.text)
            and not (v.text[0] in "$€£" and v.text.endswith("%"))
        ):
            continue
        if pairs and not adjacent(pairs[-1][1], k):
            flush()
        pairs.append((k, v))
    flush()
    return result
