"""Optional structural evidence for repeated listings. No text is removed or classified here."""

import re
from collections import Counter
from dataclasses import dataclass

from viyoo_passages import Span


@dataclass(frozen=True)
class Listing:
    title: Span
    description: Span
    metadata: tuple[Span, Span]
    key: str


_KEY = re.compile(r"\b[A-Za-z]{1,8}\d[A-Za-z0-9]{2,12}\b")


def listings(text):
    """Index runs of >=3 distinct titled cards with two compact metadata lines.

    Title and description must repeat a literal catalog key. No page-level key
    propagation. Return an offset index into this exact input, never altered text.
    """
    if len(text) > 3_000_000:
        return {}
    lines = []
    for m in re.finditer(r"[^\r\n\u2028\u2029]+", text):
        raw = m.group()
        value = raw.strip()
        if not value:
            continue
        if len(lines) >= 20000:
            return {}
        start = m.start() + len(raw) - len(raw.lstrip())
        lines.append(Span(start, start + len(value), value))
    by_line = {}
    for i in range(len(lines) - 3):
        title, body, label, detail = lines[i : i + 4]
        if not (
            10 <= len(title.text) <= 200
            and 48 <= len(body.text) <= 420
            and len(label.text) <= 24
            and len(detail.text) <= 32
            and len(label.text.split()) <= 3
            and len(detail.text.split()) <= 5
            and detail.end - title.start <= 750
        ):
            continue
        keys = set(_KEY.findall(body.text))
        if len(keys) != 1:
            continue
        key = keys.pop()
        if not re.search(r"(?<!\w)" + re.escape(key) + r"(?!\w)", title.text):
            continue
        by_line[i] = Listing(title, body, (label, detail), key)
    result = {}

    def adjacent(i):
        return (
            i in by_line
            and i - 4 in by_line
            and by_line[i].title.start - by_line[i - 4].metadata[-1].end <= 32
        )

    for i, first in by_line.items():
        if adjacent(i):
            continue
        run = [first]
        i += 4
        while adjacent(i):
            run.append(by_line[i])
            i += 4
        counts = Counter(x.key for x in run)
        if sum(n == 1 for n in counts.values()) >= 3:
            result.update((x.description.start, x) for x in run if counts[x.key] == 1)
    return result
