"""Source offsets and local context for ordinary renderer output. No topic or date inference."""

import re
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from html.parser import HTMLParser

_HEADING = re.compile(r"h[1-6]")
_MARKDOWN = re.compile(r"#{1,6}\s+\S")
_LINE = re.compile(r"[^\r\n\u2028\u2029]+")


def _key(text):
    return " ".join(text.casefold().split())


class _Headings(HTMLParser):
    """Only recognize complete, unambiguous headings present as lines in the ordinary view."""

    def __init__(self):
        super().__init__()
        self.tag = None
        self.labels = Counter()
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if _HEADING.fullmatch(tag):
            self.tag = tag
            self.parts = []

    def handle_data(self, data):
        if self.tag:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if tag == self.tag:
            self.labels[_key("".join(self.parts))] += 1
            self.tag = None


@dataclass(frozen=True)
class Span:
    start: int
    end: int
    text: str


@dataclass(frozen=True)
class Passage:
    body: Span
    heading: Span | None
    question: Span | None


@dataclass(frozen=True)
class Witness:
    passage: Passage
    quote: Span


def passages(text, html=""):
    """Return independent ordinary lines. Context is a pointer, never prepended evidence."""
    if len(text) > 3_000_000 or len(html) > 3_000_000:
        return []
    labels = _Headings()
    if html:
        try:
            labels.feed(html)
            labels.close()
        except (ValueError, AssertionError, OverflowError):
            # Malformed markup cannot supply context. Keep the ordinary lines.
            labels = _Headings()
    lines = []
    for match in _LINE.finditer(text):
        raw = match.group()
        body = raw.strip()
        if not body:
            continue
        if len(lines) >= 20000:
            return []
        start = match.start() + len(raw) - len(raw.lstrip())
        lines.append(Span(start, start + len(body), body))
    counts = Counter(_key(line.text) for line in lines)
    heading = question = None
    out = []
    for line in lines:
        key = _key(line.text)
        if _MARKDOWN.match(line.text) or key in labels.labels:
            heading = line if counts[key] == 1 and labels.labels[key] <= 1 else None
            question = None
            continue
        if line.text.endswith(("?", "？")) and len(line.text) <= 200:
            question = line if counts[key] == 1 else None
            heading = None
            continue
        if line.text in {"+", "−"}:
            continue
        if "\t" in line.text or "|" in line.text:
            # A row needs the separate table reader. Do not treat it as prose.
            heading = question = None
            continue
        if heading and line.start - heading.end > 2000:
            heading = None
        if question and line.start - question.end > 24:
            question = None
        out.append(Passage(line, heading, question))
        question = None
    return out


class Index:
    """Unique, contiguous source witnesses with Python character offsets into the original text."""

    def __init__(self, text, html=""):
        self.digest = sha256(text.encode("utf-8")).hexdigest()
        self.passages = passages(text, html)
        self._text = text if self.passages else ""
        self._keys = [_key(p.body.text) for p in self.passages]
        self._whole = _key(self._text)

    def bind(self, quote):
        """Reject repeated text, partial words, cross-line joins and nonliteral punctuation."""
        key = _key(quote)
        if not key or len(quote) > 4096 or any(c in quote for c in "\r\n\u2028\u2029"):
            return None
        start = self._whole.find(key)
        if start < 0 or self._whole.find(key, start + 1) >= 0:
            return None
        for passage, body in zip(self.passages, self._keys):
            if key not in body:
                continue
            # Locate in original text without using indices into the case-folded copy.
            pattern = r"\s+".join(map(re.escape, quote.split()))
            raw = passage.body.text
            hit = re.search(pattern, raw, re.IGNORECASE)
            if not hit or _key(hit.group()) != key:
                return None
            a, b = hit.span()
            if (a and raw[a - 1].isalnum() and raw[a].isalnum()) or (
                b < len(raw) and raw[b - 1].isalnum() and raw[b].isalnum()
            ):
                return None
            # Reject partial numeric fields including a truncated decimal or range.
            if raw[a].isdigit() and re.search(r"\d[.,–—/-]$", raw[:a]):
                return None
            if raw[b - 1].isdigit() and re.match(r"[.,–—/-]\d", raw[b:]):
                return None
            offset = passage.body.start
            return Witness(passage, Span(offset + a, offset + b, hit.group()))
        return None
