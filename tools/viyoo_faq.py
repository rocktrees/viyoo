"""Review only. Cross-check explicit HTML disclosures against the page's own FAQ metadata."""

import json
import re
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from html.parser import HTMLParser


@dataclass(frozen=True)
class Answer:
    digest: str
    ordinal: int
    question: str
    answer: str


def _norm(value):
    return " ".join(value.split())


def _distinct(items):
    result = dict(items)
    if len(result) != len(items):
        raise ValueError("duplicate JSON key")
    return result


def _schema(data):
    root = json.loads(data, object_pairs_hook=_distinct)
    for obj in root if isinstance(root, list) else [root]:
        if not isinstance(obj, dict) or obj.get("@context") not in (
            "https://schema.org",
            "https://schema.org/",
        ):
            continue
        for page in obj.get("@graph", [obj]):
            if not isinstance(page, dict) or page.get("@type") != "FAQPage":
                continue
            for item in page["mainEntity"]:
                if item.get("@type") != "Question":
                    raise ValueError("question required")
                answer = item["acceptedAnswer"]
                if answer.get("@type") != "Answer":
                    raise ValueError("answer required")
                yield _norm(item["name"]), _norm(answer["text"])


class _Reader(HTMLParser):
    void = frozenset(
        {
            "area",
            "base",
            "br",
            "col",
            "embed",
            "hr",
            "img",
            "input",
            "link",
            "meta",
            "param",
            "source",
            "track",
            "wbr",
        }
    )

    def __init__(self):
        super().__init__()
        self.stack = []
        self.scripts = []
        self.parts = None
        self.rows = []
        self.seen = 0
        self.questions = Counter()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if len(a) != len(attrs):
            raise ValueError("ambiguous attributes")
        hidden = (
            "hidden" in a
            or "inert" in a
            or (a.get("aria-hidden") or "").lower() == "true"
            or re.search(
                r"display\s*:\s*none|visibility\s*:\s*hidden",
                a.get("style") or "",
                re.IGNORECASE,
            )
            or tag
            in {"form", "template", "noscript", "nav", "aside", "footer", "dialog"}
        )
        hidden = bool(hidden or (self.stack and self.stack[-1][1]))
        if tag == "script":
            self.collect = not hidden and a.get("type") == "application/ld+json"
        if tag == "script" and self.collect:
            self.scripts.append([])
        if tag == "details":
            self.seen += 1
            if self.parts is not None or self.seen > 128:
                raise ValueError("nested or excessive disclosures")
            self.parts = [[], []]
            self.valid = not hidden and any(
                t in ("main", "article") for t, _ in self.stack
            )
            self.phase = -1
        elif self.parts is not None:
            if tag == "summary" and self.phase == -1 and self.stack[-1][0] == "details":
                self.phase = 0
            elif tag not in {
                "div",
                "span",
                "p",
                "b",
                "strong",
                "em",
                "i",
                "a",
                "svg",
                "path",
                "br",
            }:
                self.valid = False
            if tag in {"div", "p", "br"} and self.phase >= 0:
                self.parts[self.phase].append(" ")
            if hidden and tag not in {"svg", "path"}:
                self.valid = False
        if tag not in self.void:
            self.stack.append((tag, hidden))

    def handle_data(self, data):
        if self.stack and self.stack[-1][0] == "script" and self.collect:
            self.scripts[-1].append(data)
        if self.parts is not None and data.strip():
            if (
                self.phase < 0
                or self.stack[-1][1]
                or self.stack[-1][0] in ("svg", "path")
            ):
                self.valid = False
            else:
                self.parts[self.phase].append(data)
        elif self.parts is not None and self.phase >= 0:
            self.parts[self.phase].append(data)

    def handle_endtag(self, tag):
        if tag in self.void:
            return
        if not self.stack or self.stack[-1][0] != tag:
            raise ValueError("ambiguous HTML scope")
        self.stack.pop()
        if self.parts is not None and self.phase >= 0 and tag in {"div", "p"}:
            self.parts[self.phase].append(" ")
        if tag == "summary" and self.parts is not None:
            self.phase = 1
        if tag == "details":
            q, a = (_norm("".join(chunk)) for chunk in self.parts)
            self.questions[q] += 1
            if (
                self.valid
                and self.phase == 1
                and 0 < len(q) <= 240
                and 0 < len(a) <= 1600
            ):
                self.rows.append((self.seen, q, a))
            self.parts = None


def faq_pairs(html):
    """Independent review records only. Never replace ordinary text on failure."""
    if (
        not isinstance(html, str)
        or len(html) > 3_000_000
        or "FAQPage" not in html
        or "<details" not in html.lower()
    ):
        return []
    r = _Reader()
    try:
        digest = sha256(html.encode()).hexdigest()
        r.feed(html)
        r.close()
        if r.stack or len(r.scripts) > 64:
            return []
        pairs = [pair for parts in r.scripts for pair in _schema("".join(parts))]
    except (
        AssertionError,
        IndexError,
        AttributeError,
        TypeError,
        ValueError,
        KeyError,
        RecursionError,
        OverflowError,
    ):
        return []
    counts = Counter(q for q, _ in pairs)
    answers = dict(pairs)
    return [
        Answer(digest, n, q, a)
        for n, q, a in r.rows
        if r.questions[q] == counts[q] == 1 and answers.get(q) == a
    ]
