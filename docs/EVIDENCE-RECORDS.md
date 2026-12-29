# Deterministic records from ordinary text

A record contains one complete source passage, its heading or question if known, literal fields with separate source offsets, and the digest of the original input. No model, network or generated summary is involved. This optional client tool builds on the [passage index](PASSAGE-INDEX.md). The browser and ordinary text output are unchanged.

```python
from viyoo_passages import Index
from viyoo_records import records

text = "## Field trials\nSeries A lasted 14 days under continuous observation."
index = Index(text)

def select(passage):
    if passage.heading and passage.body.text.startswith("Series A "):
        return {"group": ("heading", "Field trials"), "duration": ("body", "14 days")}
    return {}

record, = records(index, select)
for field in record.fields:
    assert text[field.span.start:field.span.end] == field.span.text
assert record.passage.body.text.endswith("under continuous observation.")
```

Put tools on PYTHONPATH. The application supplies its schema in a selector and chooses which passages qualify. Use body, heading or question as the scope. The reader checks every requested field inside that specific source span. Repeated or missing values, unknown scopes and ambiguous bodies suppress the record. It never joins siblings, silently shortens a paragraph or borrows a value from elsewhere. Matching tolerates case and whitespace differences. Currency, punctuation, decimal characters and unit spelling matter.

Use up to 32 fields of up to 512 characters each. The passage index limits still apply. The digest and character offsets refer to the exact ordinary string passed to Index, including newlines. Retain the complete record for review. Context is evidence of location, with no guarantee of relevance or truth. The calling application must verify subject, scope and qualifiers before use. A record count is not a count of distinct facts.

Run `python3 -B tests/smoke/test_evidence_records.py` to test field binding, rejected joins, stable order and exact source offsets.

## Optional FAQ review

When ordinary text misses an expandable answer, call `viyoo_faq.faq_pairs(html)` separately on the same authorized HTML snapshot. Each pair includes the HTML SHA-256 and one-based disclosure ordinal. Reconstruct the input to a single record as `pair.question + "\n" + pair.answer`. Keep its offsets and digest separate from ordinary text. Never append it to default output or use it to satisfy an acquisition or safety gate.

This narrow reader requires a unique native details/summary in main or article and an identical question and answer in FAQPage JSON-LD after whitespace normalization. The two representations come from one publisher. They cannot corroborate truth or prove rendered visibility. Known hidden content, nested disclosures, unsupported elements, mismatches and ambiguous markup can suppress output. No JavaScript, stylesheet evaluation or extra requests. Inputs over 3 million characters and documents with more than 128 disclosures or 64 matching script blocks are declined.

Run `python3 -B tests/smoke/test_faq.py` for agreement, duplicate, hidden-content and scope tests.
