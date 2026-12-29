"""Deterministic whole-passage records. Field selectors belong to the caller."""

import re
from dataclasses import dataclass

from viyoo_passages import Passage, Span


@dataclass(frozen=True)
class Field:
    name: str
    scope: str
    span: Span


@dataclass(frozen=True)
class Record:
    digest: str
    passage: Passage
    fields: tuple[Field, ...]


def _find(scope, value):
    if not scope or not value.strip() or len(value) > 512:
        return None
    # Match whitespace and case but retain punctuation and original coordinates.
    pattern = r"\s+".join(map(re.escape, value.split()))
    match = re.search(pattern, scope.text, re.IGNORECASE)
    if not match:
        return None
    a, b = match.span()
    if re.search(pattern, scope.text[a + 1 :], re.IGNORECASE):
        return None
    if " ".join(match.group().casefold().split()) != " ".join(value.casefold().split()):
        return None
    before, after = scope.text[:a], scope.text[b:]
    if (before and before[-1].isalnum() and match.group()[0].isalnum()) or (
        after and after[0].isalnum() and match.group()[-1].isalnum()
    ):
        return None
    # A sign or leading decimal is part of a quantity. Never flip its meaning.
    if match.group()[0].isdigit() and re.search(r"(?:[+−-]|[.]|\d[,–—/])$", before):
        return None
    if match.group()[-1].isdigit() and re.match(r"[.,–—/-]\d", after):
        return None
    return Span(scope.start + a, scope.start + b, match.group())


def records(index, select):
    """Yield one whole, unique body with all requested literal fields or skip it.

    select(passage) returns a mapping from field name to (scope, literal).
    An empty mapping declines the passage. No text is generated or truncated.
    """
    for passage in index.passages:
        requested = select(passage)
        if not requested or len(requested) > 32:
            continue
        hit = index.bind(passage.body.text)
        if not hit or hit.passage != passage:
            continue
        fields = []
        for name, (scope, value) in sorted(requested.items()):
            if scope not in ("body", "heading", "question") or not name:
                break
            field = _find(getattr(passage, scope), value)
            if not field:
                break
            fields.append(Field(name, scope, field))
        else:
            yield Record(index.digest, passage, tuple(fields))
