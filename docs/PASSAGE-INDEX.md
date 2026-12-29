# Exact prose witnesses for ordinary text

Use this optional Python helper when the reader has ordinary text and needs to check a citation against the passage where it occurred. It neither loads a URL nor changes browser output. The table reader is [separate](GUARDED-ACQUISITION.md).

```python
from viyoo_passages import Index

text = "## Installation\nWhen is the seal fitted?\n+\nInstall the seal before tightening."
index = Index(text)
hit = index.bind("seal before tightening")
assert hit.passage.question.text == "When is the seal fitted?"
assert text[hit.quote.start:hit.quote.end] == hit.quote.text
```

Put tools on PYTHONPATH. Pass the exact decoded ordinary string and, optionally, the HTML from the same response. The digest is SHA-256 of that string encoded as UTF-8. Offsets count Python characters and exclude the end. Keep the digest with a stored citation and verify it before using the offsets.

* Iterate index.passages to discover prose without a reference list. A passage has an independent body, an optional heading and an optional question. All three carry original spans. A question applies only to its next answer, allowing an intervening expansion symbol. Context never becomes part of the quoted text.
* Heading cues come from explicit Markdown headings or unambiguous HTML headings that also occur as whole ordinary lines. These cues are approximate. Static HTML does not prove visibility. Use structural browser context when available. A shared heading alone does not establish a subject, date, qualifier or factual claim.
* bind() matches a single passage, allowing case and whitespace variation. It declines repeated text, cross-line joins, partial words, clipped numeric fields and pipe or tab rows. Ambiguous results stay in the original. An unbound citation can still be legitimate. The index is additive.
* Bound inputs to three million characters, 20,000 nonempty lines and 4,096 characters per quote. Oversize inputs have no bindings. Reuse the index for all quotes from one document. Do not expose the source or spans in telemetry.

Run `python3 -B tests/smoke/test_passage_index.py` for the isolated suite.

To extract several literal fields with complete source context, see [evidence records](EVIDENCE-RECORDS.md).
