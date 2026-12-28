"""Find isolated visible prose for manual review in a context response.

Return positions only. Never change the page decision, join runs or infer
applicability. Use the original report for all headings, gaps and offsets.
"""

from collections import Counter
from unicodedata import normalize


def isolated_prose(report):
    """Yield (context index, source index) for intact, unambiguous runs."""
    warnings = set(report["warnings"])
    if (
        report["fallback"] is not True
        or not warnings
        or warnings - {"hidden_prose", "filtered_prose"}
    ):
        return
    for i, j, gaps in _intact(report):
        if not gaps:
            yield i, j


def article_prose(report):
    """Yield (context, source, gap indices) for review on warning-free pages.

    Check the entire block against ordinary output separately. Never infer
    relationships to sibling blocks, including lists following a paragraph.
    """
    if report["fallback"] is not False or report["warnings"]:
        return
    for i, j, gaps in _intact(report):
        block = report["context"][i]
        if (
            block["scope"]["article"]
            and not block["scope"]["item"]
            and block["first_node"] == block["last_node"] != 0
        ):
            yield i, j, gaps


def _intact(report):
    if (
        any(
            report[k] is not False
            for k in (
                "context_truncated",
                "sources_truncated",
                "protected_truncated",
                "form_context_truncated",
                "components_truncated",
            )
        )
        or report.get("landmarks_truncated", False) is not False
        or report.get("disclosures_truncated", False) is not False
        or report["grid_warnings"]
    ):
        return

    def literal(text):
        return " ".join(normalize("NFC", text).split())

    blocks, spans = report["context"], report["sources"]
    # A gap elsewhere in the landmark may contain a qualifier.
    touched = {}
    for i, block in enumerate(blocks):
        if block["kind"] == "gap":
            for node in set(block["scope"].values()) - {0}:
                touched.setdefault(node, []).append(i)
    gaps = {node: tuple(indices) for node, indices in touched.items()}
    interrupted = {s["group"] for s in spans if s["interrupted"]}
    keys = [(s["first_node"], s["last_node"]) for s in spans]
    by_nodes = {key: i for i, key in enumerate(keys)}
    if len(by_nodes) != len(keys):
        return
    counts = Counter(literal(b["text"]) for b in blocks)
    raw = report["text"].encode()
    for i, b in enumerate(blocks):
        if b["kind"] != "prose":
            continue
        scope = b["scope"]
        root = scope["article"] or scope["main"]
        if not root or scope["form"]:
            continue
        j = by_nodes.get((b["first_node"], b["last_node"]))
        if j is None:
            continue
        span = spans[j]
        if (
            not span["group"]
            or span["group"] in interrupted
            or span["heading"]
            or not span["owner"]
            or not span["scope"]
            or span["scope"] not in scope.values()
        ):
            continue
        start, end = span["start_byte"], span["end_byte"]
        if not 0 <= start < end <= len(raw):
            continue
        text = literal(b["text"])
        if text and counts[text] == 1 and literal(raw[start:end].decode()) == text:
            yield i, j, gaps.get(root, ())


def isolated_form_prose(report, ordinary):
    """Yield form_context indices for entire passages witnessed by ordinary text.

    Compare one snapshot, preserving punctuation and case. A match locates
    prose for inspection only. No heading or neighboring text is attached.
    """
    warnings = set(report["warnings"])
    if (
        report["fallback"] is not True
        or not warnings.intersection({"filtered_prose", "filtered_structure"})
        or warnings
        - {
            "filtered_prose",
            "filtered_structure",
            "hidden_prose",
            "relaxed_classes",
            "empty_view",
        }
        or report["grid_warnings"]
        or any(
            report.get(k) is not False
            for k in ("context_truncated", "form_context_truncated")
        )
        or any(v is not False for k, v in report.items() if k.endswith("_truncated"))
    ):
        return

    def literal(text):
        return " ".join(normalize("NFC", text).split())

    blocks = report["form_context"]
    # A missing qualifier anywhere in the same article or main can change
    # the meaning. A control outside the landmark cannot supply context.
    interrupted = {
        b["scope"][key]
        for b in blocks
        if b["kind"] == "gap"
        for key in ("main", "article")
        if b["scope"][key]
    }
    plain = literal(ordinary)
    counts = Counter(literal(b["text"]) for b in blocks if b["kind"] == "prose")
    for index, block in enumerate(blocks):
        scope = block["scope"]
        if (
            block["kind"] != "prose"
            or not scope["form"]
            or not (scope["main"] or scope["article"])
            or interrupted.intersection((scope["main"], scope["article"]))
            or not block["node"]
            or not block["first_node"]
            or not block["last_node"]
        ):
            continue
        text = literal(block["text"])
        if not text or counts[text] != 1:
            continue
        pos = plain.find(text)
        if pos < 0 or pos != plain.rfind(text):
            continue
        end = pos + len(text)
        if (pos == 0 or plain[pos - 1] == " ") and (
            end == len(plain) or plain[end] == " "
        ):
            yield index
