"""Locate old flattened references in Viyoo grids without flattening the result.

Use only for review of legacy data. A hit says nothing about the meaning of
a column or the applicability of the row. Read the original grid by index.
"""

from dataclasses import dataclass
from itertools import groupby
from unicodedata import normalize


@dataclass(frozen=True)
class RowLocation:
    grid: int
    row: int
    nodes: tuple[int, ...]
    boundaries: tuple[int, ...]


def _key(text):
    return " ".join(normalize("NFC", text).split())


def locate_rows(report, references):
    """Return one location or None per reference. Require a whole, unique body row.

    Legacy HTML text extractors sometimes lost *every* separator between
    adjacent table cells. Reproduce only this one serialization for lookup.
    Never erase internal spaces, punctuation, signs or units. Return the
    physical cells and their boundaries, never a joined evidence string.
    """
    queries = [_key(q) for q in references]
    hits = {q: None for q in queries if q}
    seen = set()
    if not hits or report["fallback"] or report["warnings"]:
        return [None] * len(queries)
    for index, grid in enumerate(report["grids"]):
        if grid["warnings"]:
            continue
        width = len(grid["columns"])
        if width < 2 or not grid["header_rows"]:
            continue
        for ordinal, group in groupby(grid["cells"], key=lambda cell: cell["row"]):
            if ordinal < grid["header_rows"] or grid["rows"][ordinal]["kind"] != "body":
                continue
            cells = list(group)
            if len(cells) != width or any(
                c["rowspan"] != 1
                or c["colspan"] != 1
                or c["column"] != col
                or "\n" in c["value"]
                for col, c in enumerate(cells)
            ):
                continue
            fields = [_key(c["value"]) for c in cells]
            if not all(fields):
                continue
            key = "".join(fields)
            if key not in hits:
                continue
            if key in seen:
                hits[key] = None
                continue
            seen.add(key)
            offsets = []
            end = 0
            for field in fields[:-1]:
                end += len(field)
                offsets.append(end)
            hits[key] = RowLocation(
                index, ordinal, tuple(c["node"] for c in cells), tuple(offsets)
            )
    return [hits.get(q) for q in queries]
