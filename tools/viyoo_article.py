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


class _LeadingNavigation(HTMLParser):
    """Find one explicit inline link trail before article content."""

    def __init__(self):
        super().__init__()
        self.stack = []
        self.landmarks = 0
        self.root = self.links = 0
        self.active = None
        self.link_start = None
        self.closed = self.started = False
        self.nav = []
        self.heading = []
        self.document = []

    def handle_starttag(self, tag, attrs):
        if len(self.stack) >= 128:
            raise ValueError("depth")
        blocked = _hidden(attrs) or tag in _BLOCK | {"form"}
        if tag in ("main", "article") and not self.root:
            self.landmarks += 1
            if not blocked and not any(b for _, b in self.stack):
                self.root = len(self.stack) + 1
        if self.active:
            if blocked or tag not in _INLINE:
                raise ValueError("non-inline content")
            if tag == "a" and self.active == "nav":
                if self.link_start is not None:
                    raise ValueError("nested anchor")
                self.link_start = len(self.nav)
        elif self.root and not self.started:
            if tag in ("nav", "h1"):
                if any(b for _, b in self.stack) or _hidden(attrs):
                    raise ValueError("hidden")
                if tag == "nav" and self.nav:
                    raise ValueError("multiple trails")
                self.active = tag
                self.started = tag == "h1"
            elif tag in ("p", "table", "li", "blockquote", "pre", "h2", "h3", "h4", "h5", "h6"):
                self.started = True
        if tag not in _VOID:
            self.stack.append((tag, blocked))

    def handle_endtag(self, tag):
        for i in range(len(self.stack)-1, -1, -1):
            if self.stack[i][0] == tag:
                if self.active:
                    if i != len(self.stack)-1:
                        raise ValueError("ambiguous close")
                    if tag == "a" and self.link_start is not None:
                        if _key("".join(self.nav[self.link_start:])):
                            self.links += 1
                        self.link_start = None
                    if tag == self.active:
                        self.active = None
                if self.root and i < self.root:
                    self.closed = i == self.root-1 and i == len(self.stack)-1
                    self.root = 0
                del self.stack[i:]
                return
        if self.active:
            raise ValueError("unbalanced trail")

    def handle_data(self, data):
        if not self.cdata_elem:
            self.document.append(data)
        if self.active == "nav":
            self.nav.append(data)
        elif self.active == "h1":
            self.heading.append(data)


def article_navigation(html, ordinary):
    """Return one half-open navigation range, or None. Keep all other lines."""
    if not isinstance(html, str) or not isinstance(ordinary, str):
        return None
    if not html or not ordinary or max(len(html), len(ordinary)) > 3_000_000:
        return None
    index = _LeadingNavigation()
    try:
        index.feed(html)
        index.close()
    except (ValueError, AssertionError, OverflowError):
        return None
    if index.landmarks != 1 or not index.closed or index.links < 2:
        return None
    trail = _key("".join(index.nav))
    heading = _key("".join(index.heading))
    if not trail or not heading or trail == heading:
        return None
    if (_key("".join(index.document)).count(trail) != 1
            or _key(ordinary).count(trail) != 1):
        return None
    hits = []
    for match in _LINE.finditer(ordinary):
        key = _key(match[0])
        if key == trail or key == heading:
            hits.append((key, match.span()))
    if [key for key, _ in hits] != [trail, heading]:
        return None
    return list(hits[0][1])
