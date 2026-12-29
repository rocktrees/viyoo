"""Locate independent article passages in ordinary text. No rendering or fetches."""

import re
from collections import Counter
from html.parser import HTMLParser

_VOID = set("area base br col embed hr img input link meta param source track wbr".split())
_BLOCK = set("nav aside footer dialog label button select textarea template noscript script style "
             "iframe object svg math details fieldset menu canvas".split())
_INLINE = set("a abbr b bdi bdo cite code del em i ins mark q s small span strong sub sup time u wbr".split())
_LINE = re.compile(r"[^\r\n\u2028\u2029]+")


def _key(text):
    return " ".join(text.split())


def _hidden(attrs):
    return any(
        name in ("hidden", "inert", "contenteditable") or
        (name == "aria-hidden" and (value or "").strip().lower() == "true") or
        (name == "style" and re.search(r"(display\s*:\s*none|visibility\s*:\s*hidden)", value or "", re.I)) or
        (name == "role" and (value or "").lower() in ("navigation", "dialog", "menu", "button"))
        for name, value in attrs
    )


class _Index(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.headings = 0
        self.root = 0
        self.block = None
        self.heading = ""
        self.parts = []
        self.rows = []
        self.images = []
        self.image_number = 0
        self.pending = []
        self.closed = False

    def handle_starttag(self, tag, attrs):
        if len(self.stack) >= 128:
            raise ValueError("depth")
        if tag == "img":
            self.image_number += 1
        if tag == "h1":
            self.headings += 1
        blocked = tag in _BLOCK or _hidden(attrs)
        if self.block:
            if blocked or tag not in _INLINE | {"br", "img"}:
                self.block = None
            elif tag == "br":
                self.parts.append("\n")
            elif tag == "img" and self.block == "p":
                alt = [v for k, v in attrs if k == "alt" and v]
                if len(alt) == 1 and 0 < len(alt[0]) <= 1024:
                    self.pending.append((self.image_number, alt[0]))
        if tag in ("h1", "p") and not self.closed and not blocked:
            ancestors = [t for t, _ in self.stack]
            if not any(b for _, b in self.stack) and not any(t in ("p", "h1") for t in ancestors):
                if tag == "h1":
                    # A form is permitted only outside an explicit article landmark.
                    for depth in range(len(ancestors), 0, -1):
                        t = ancestors[depth-1]
                        if t == "form":
                            break
                        if t in ("article", "main", "div", "section"):
                            if "form" not in ancestors or t in ("article", "main"):
                                self.root = depth
                                break
                if self.root and (tag == "h1" or self.heading):
                    inside = ancestors[self.root:]
                    if not set(inside).intersection(("form", "article", "main", "table")):
                        self.block, self.parts, self.pending = tag, [], []
        if tag not in _VOID:
            self.stack.append((tag, blocked))

    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1, -1, -1):
            if self.stack[i][0] == tag:
                break
        else:
            return
        popped = self.stack[i:]
        del self.stack[i:]
        if self.block and any(t == self.block for t, _ in popped):
            if self.block == tag and len(popped) == 1:
                value = "".join(self.parts)
                if tag == "h1":
                    self.heading = _key(value)
                else:
                    for line in value.splitlines():
                        if _key(line):
                            self.rows.append(_key(line))
                    self.images.extend(self.pending)
            self.block = None
        if i < self.root:
            self.closed = i == self.root - 1
            self.root = 0

    def handle_data(self, data):
        if self.block:
            self.parts.append(data)


def article_index(html, ordinary):
    """Return review pointers into unchanged ordinary text, never a joined article.

    Offsets are half-open Unicode code point positions. Image alternatives are
    separate metadata identified by one-based HTML image order.
    """
    if not isinstance(html, str) or not isinstance(ordinary, str):
        return None
    if not html or not ordinary or max(len(html), len(ordinary)) > 3_000_000:
        return None
    index = _Index()
    try:
        index.feed(html)
        index.close()
    except (ValueError, AssertionError, OverflowError):
        return None
    if index.headings != 1 or not index.heading or not index.closed:
        return None
    lines = {}
    counts = Counter()
    for m in _LINE.finditer(ordinary):
        key = _key(m[0])
        if key:
            counts[key] += 1
            lines[key] = m.span()
    if counts[index.heading] != 1:
        return None
    heading = lines[index.heading]
    end = heading[1]
    spans = []
    substantial = 0
    size = 0
    for row in index.rows:
        if counts[row] != 1:
            continue
        start, stop = lines[row]
        if start < end:
            return None
        spans.append([start, stop])
        end = stop
        size += len(row)
        substantial += len(row) >= 120
    if substantial < 3 or size < 800 or len(spans) > 1000 or len(index.images) > 128:
        return None
    return {"heading": list(heading), "paragraphs": spans,
            "image_alternatives": [{"image": n, "alt": alt} for n, alt in index.images]}
