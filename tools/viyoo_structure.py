"""Optional field index over ordinary Viyoo text. Never infer or replace text."""

import re
from html.parser import HTMLParser

VOID = {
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
IGNORE = {
    "script",
    "style",
    "template",
    "noscript",
    "iframe",
    "svg",
    "form",
    "select",
    "textarea",
}
INLINE = {
    "a",
    "abbr",
    "b",
    "bdi",
    "bdo",
    "cite",
    "code",
    "em",
    "i",
    "mark",
    "s",
    "small",
    "span",
    "strong",
    "sub",
    "sup",
    "time",
    "u",
    "var",
}
SCAFFOLD = {"thead", "tbody"}


def norm(s):
    return " ".join(s.split())


def hidden(attrs):
    return (
        "hidden" in attrs
        or "inert" in attrs
        or (attrs.get("aria-hidden") or "").lower() == "true"
        or re.search(
            r"display\s*:\s*none|visibility\s*:\s*(hidden|collapse)",
            attrs.get("style") or "",
            re.IGNORECASE,
        )
    )


class Reader(HTMLParser):
    """Reject a whole ambiguous table. Require explicit, balanced markup for its cells."""

    def __init__(self):
        super().__init__()
        self.records = []
        self.stack = []
        self.ignore = 0
        self.table = self.row = self.cell = None
        self.ordinal = -1

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "table":
            self.ordinal += 1
        if self.ignore or tag in IGNORE or hidden(a):
            if self.table is not None:
                self.bad = True
            if tag not in VOID:
                self.ignore += 1
            return
        parent = self.stack[-1] if self.stack else None
        if tag == "table" and self.table is None:
            self.bad = False
            self.table, self.row, self.cell = [], None, None
            self.table_depth = len(self.stack)
        elif self.table is not None:
            if len(a) != len(attrs) or any(
                a.get(k, "1") != "1" for k in ("rowspan", "colspan")
            ):
                self.bad = True
            if (
                tag == "tr"
                and parent in ("table", "thead", "tbody")
                and self.row is None
            ):
                self.row = []
            elif (
                tag in ("td", "th")
                and parent == "tr"
                and self.row is not None
                and self.cell is None
            ):
                if "headers" in a or (
                    "scope" in a and a["scope"] != ("row" if self.table else "col")
                ):
                    self.bad = True
                self.cell = (tag, [])
            elif tag in SCAFFOLD and parent == "table":
                if tag == "thead" and self.table:
                    self.bad = True
            elif tag not in INLINE or self.cell is None:
                self.bad = True
        if tag not in VOID:
            self.stack.append(tag)

    def handle_data(self, data):
        if self.ignore or self.table is None:
            return
        if self.cell:
            self.cell[1].append(data)
        elif data.strip():
            self.bad = True

    def handle_endtag(self, tag):
        if self.ignore:
            if tag not in VOID:
                self.ignore -= 1
            return
        if not self.stack:
            return
        if self.stack[-1] != tag:
            if self.table is not None:
                self.bad = True
            return
        self.stack.pop()
        if self.table is None:
            return
        if tag in ("td", "th") and self.cell and self.row is not None:
            self.row.append((tag, norm("".join(self.cell[1]))))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.table.append(self.row)
            self.row = None
        elif tag == "table" and len(self.stack) == self.table_depth:
            if not self.bad and 2 <= len(self.table) <= 256:
                self.records.append((self.ordinal, self.table))
            self.table = None


def extract(html, ordinary):
    """Require unique headers and an exact, unique whole-table witness in ordinary text."""
    if len(html) > 3_000_000 or len(ordinary) > 3_000_000:
        return []
    reader = Reader()
    try:
        reader.feed(html)
        reader.close()
    except (AssertionError, ValueError, OverflowError):
        return []
    text = " " + norm(ordinary) + " "
    out = []
    if len(reader.records) > 128:
        return []
    for n, table in reader.records:
        header = [v for kind, v in table[0] if kind == "th"]
        if not 2 <= len(header) == len(table[0]) <= 32:
            continue
        if not all(header) or len({k.casefold() for k in header}) != len(header):
            continue
        if any(
            len(row) != len(header)
            or any(
                not v or (kind != "td" and i != 0) for i, (kind, v) in enumerate(row)
            )
            for row in table[1:]
        ):
            continue
        sequence = " " + " ".join(v for row in table for _, v in row) + " "
        start = text.find(sequence)
        if start < 0 or text.find(sequence, start + 1) >= 0:
            continue
        for i, row in enumerate(table[1:], 1):
            values = [v for _, v in row]
            out.append(
                {
                    "table": n,
                    "row": i,
                    "fields": dict(zip(header, values)),
                    "witness": " ".join(values),
                }
            )
    return out


def match_row(records, quote):
    """Review aid for pipe-separated historical quotes. Never accept a substring or guessed delimiter."""
    fields = [norm(x).casefold() for x in quote.split("|")]
    if len(fields) < 2 or not all(fields):
        return None
    found = [
        r for r in records if fields == [v.casefold() for v in r["fields"].values()]
    ]
    return found[0] if len(found) == 1 else None


def pipe_view(html, ordinary):
    """Optional evidence view. Change only tabs separating witnessed, unique row cells."""
    records = extract(html, ordinary)
    if not records:
        return ordinary
    rows = {}
    for record in records:
        cells = list(record["fields"].values())
        line = "\t".join(cells)
        if "|" in line or line in rows:
            rows[line] = None
        else:
            rows[line] = " | ".join(cells)
    lines = ordinary.splitlines(keepends=True)
    positions = {}
    for i, line in enumerate(lines):
        key = line.rstrip("\r\n")
        if rows.get(key):
            positions[key] = i if key not in positions else None
    for key, i in positions.items():
        if i is not None:
            lines[i] = rows[key] + lines[i][len(key):]
    return "".join(lines)
