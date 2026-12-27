# Trace a passage to visible text

A page can include several articles and a long discussion. A single text
search can match a sentence that begins in one article and ends in the
next. Use the experimental `passages` output to keep those ranges separate
and to diagnose a warning in the same render.

```sh
out/bin/blood-browser render --no-js --clean-document --outputs markdown,text,passages \
  --html '<main><article>Å<span hidden>other</span>03</article><article>03</article></main>'
```

In the HTTP API, send the same output names in `outputs` with
`clean_document: true` and `javascript: false` to `POST /v1/render`.
A selector must resolve to one element. Use exactly the three outputs above
in any order. The response contains the complete [omission report](OMISSIONS.md)
and three additional fields.

| Field | Meaning |
| --- | --- |
| `passages` | Ordered, non-overlapping byte ranges in the returned plain text. |
| `passages_truncated` | More than 1,024 ranges were needed. The rest are unindexed. |
| `causes` | A category for each entry of `omissions`, in the same order. |

## Read a range

`start_byte` is inclusive and `end_byte` is exclusive. Index the UTF-8
encoding of **text**. Offsets refer to the rendered string, so they can
include generated spaces and line breaks. HTML and Markdown have different
offsets. In Python, the first range above covers two bytes for one letter.

```python
raw = report["text"].encode("utf-8")
for span in report["passages"]:
    fragment = raw[span["start_byte"]:span["end_byte"]].decode("utf-8")
    # Match each fragment independently. Never concatenate across a cut.
```

`first_node` and `last_node` identify the first and last contributing text
nodes. `article_node` identifies the innermost entered article or element
with role `article`. Zero means there was no article inside the selected
scope. The same article may own more than one range. Node numbers are
local to this snapshot. Never transfer them between requests.

A new range starts at an article transition or after a gap marked by the
paired reader. CSS visibility changes that mute a node split ranges on
entry and exit. A short hidden qualifier can split a range even below the
160-byte warning threshold. Whitespace between ranges can be unindexed.
No ranges survive suppression of a damaged table's text. The reader emits
offsets during the existing traversal. It does not refetch the page or
copy omitted content into the response.

## Investigate a hold

The category describes which rule ran. `comments` means the reader matched
a whole comments token, `layout` covers ambiguous layout tokens,
`interactive` covers forms or interactive roles, `header` covers the
body header, `boilerplate` covers other filtered tokens, and `visibility`
covers hidden and visibility-suppressed content. A class name can be
misleading. A filtered subtree may also be hidden. The report never
returns arbitrary class names, IDs or text from the omitted subtree.

Preserve `fallback` and every warning. Hold incomplete indexes when either
truncation flag is set. A fragment may still depend on an earlier heading,
another article or a footnote. These boundaries do not prove independent
meaning, correct reading order or that the page contains every value.
The default text, Markdown, pair and omissions interfaces are unchanged.

## Checks

```sh
blood check
blood test extract -k passages
blood test app -k passages
python3 -B tests/smoke/passages.py out/bin/blood-browser
```

An optional second executable runs the original omission checks against a
previous build. The comparison checks both views, all warnings, locations
and fallback on the same input. Fixtures use invented text only.
