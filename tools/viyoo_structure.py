"""Opt-in structured companion. Never replace the ordinary text or infer missing cells."""
from html.parser import HTMLParser
import re

def norm(s):
    return " ".join(s.split())


class Reader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.records = []
        self.table = None
        self.depth = 0
        self.ignore = None
        self.cell = self.row = None
        self.caption = self.heading = ""

    def handle_starttag(self, tag, attrs):
        if self.ignore:
            return
        if tag in ("script","style","template","noscript"):
            self.ignore = tag
            if self.depth:
                self.bad = True
            return
        if tag == "table":
            self.depth += 1
            if self.depth == 1:
                self.table, self.bad, self.row, self.cell = [], False, None, None
                self.caption = self.heading
        if self.depth:
            a = dict(attrs)
            if ("hidden" in a or a.get("aria-hidden")=="true" or
                    any(a.get(k, "1") != "1" for k in ("rowspan", "colspan")) or
                    re.search(r"display\s*:\s*none|visibility\s*:\s*hidden",a.get("style") or "",re.I)
                    or self.depth > 1):
                self.bad = True
            if tag == "tr":
                if self.row is not None:
                    self.bad = True
                self.row = []
            if tag in ("td","th"):
                if self.cell is not None or self.row is None:
                    self.bad = True
                self.cell = (tag, [])
            if tag == "br" and self.cell:
                self.cell[1].append(" ")
        elif tag in ("h1","h2","h3","h4","h5","h6"):
            self.heading, self.head = "", tag

    def handle_data(self, data):
        if not self.ignore:
            if self.depth and self.cell:
                self.cell[1].append(data)
            elif not self.depth and getattr(self,"head",None):
                self.heading += data

    def handle_endtag(self, tag):
        if self.ignore:
            if self.ignore == tag:
                self.ignore = None
            return
        if not self.depth:
            if tag == getattr(self,"head",None):
                self.head = None
            return
        if tag in ("td","th"):
            if not self.cell or self.cell[0]!=tag or self.row is None:
                self.bad = True
            else:
                self.row.append((tag, norm("".join(self.cell[1]))))
            self.cell = None
        elif tag == "tr":
            if not self.row or self.cell:
                self.bad = True
            else:
                self.table.append(self.row)
            self.row = None
        elif tag == "table":
            self.depth -= 1
            if not self.depth and not self.bad and self.row is None and len(self.table)>1:
                self.records.append((norm(self.caption),self.table))


def extract(html, ordinary):
    """Require an exact row witness in renderer order and a simple, unique header."""
    reader = Reader()
    reader.feed(html)
    reader.close()
    text = norm(ordinary)
    out = []
    for n,(heading,table) in enumerate(reader.records):
        header = [value for kind,value in table[0] if kind == "th"]
        if not 2 <= len(header) == len(table[0]) <= 32 or len(set(k.casefold() for k in header))!=len(header):
            continue
        if not all(header) or len(table)>256:
            continue
        if any(len(row)!=len(header) or any(not value or (kind!="td" and i!=0)
               for i,(kind,value) in enumerate(row)) for row in table[1:]):
            continue
        sequence = " ".join(v for row in table for _,v in row)
        start = text.find(sequence)
        if start < 0 or text.find(sequence,start+1)>=0:
            continue
        if (start and text[start-1]!=" ") or (start+len(sequence)<len(text) and text[start+len(sequence)]!=" "):
            continue
        for row_id,row in enumerate(table[1:],1):
            values=[v for _,v in row]
            out.append(dict(table=n,row=row_id,heading=heading if heading and text[:start].endswith(heading+" ") else "",
                            fields=dict(zip(header,values)),witness=" ".join(values)))
    return out
